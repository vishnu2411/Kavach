"""Stateless Meta WhatsApp Cloud API Webhook (`/webhook/whatsapp`) & Guardian Pairing Routes."""

from __future__ import annotations

import hashlib
import hmac
import time

from fastapi import APIRouter, BackgroundTasks, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field

from app.config import get_settings
from app.core.official_alternatives import get_official_alternative
from app.models.schemas import InputModality
from app.schemas.pipeline import IncidentLossStatus
from app.services.agent_judge import judge_with_antigravity
from app.services.audio_service import validate_audio_bytes
from app.services.check_rules import run_check_rules
from app.services.guardian_alert import (
    build_redacted_family_share,
    create_guardian_token,
    send_guardian_alert_if_eligible,
)
from app.services.incident_kit import build_incident_kit
from app.services.judge_service import run_judge_step
from app.services.rag_retriever import retrieve_contrastive
from app.services.read_service import read_result_to_extracted_message, run_read_step
from app.services.tts_service import synthesize_regional_tts
from app.services.whatsapp_client import (
    download_media_in_memory,
    format_whatsapp_reply,
    send_audio_message,
    send_text_message,
)

router = APIRouter(tags=["whatsapp-and-guardian"])

_WAMID_TTL_SECONDS = 300.0
_SEEN_WAMIDS: dict[str, float] = {}


def is_duplicate_wamid(wamid: str, now: float | None = None) -> bool:
    """Return True if `wamid` was already seen within the 5-minute TTL; otherwise record and return False."""
    ts = time.monotonic() if now is None else now
    expired = [k for k, exp in _SEEN_WAMIDS.items() if exp <= ts]
    for k in expired:
        _SEEN_WAMIDS.pop(k, None)
    if wamid in _SEEN_WAMIDS:
        return True
    _SEEN_WAMIDS[wamid] = ts + _WAMID_TTL_SECONDS
    return False


def verify_whatsapp_signature(raw_body: bytes, signature_header: str | None, app_secret: str) -> bool:
    """Verify Meta `X-Hub-Signature-256: sha256=<hex>` using constant-time HMAC comparison."""
    if not app_secret:
        return True
    if not signature_header or not signature_header.startswith("sha256="):
        return False
    provided = signature_header.split("=", 1)[1].strip()
    expected = hmac.new(app_secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(provided, expected)


async def _process_whatsapp_message_ephemeral(message: dict[str, object]) -> None:
    """Run unified Kavach pipeline strictly in RAM and reply via WhatsApp Cloud API; wipe references in finally."""
    sender = str(message.get("from") or "")
    msg_type = str(message.get("type") or "")
    text = ""
    file_bytes: bytes | None = None
    mime_type: str | None = None
    modality: InputModality = "text"

    try:
        if msg_type == "text":
            text = str((message.get("text") or {}).get("body", ""))  # type: ignore[union-attr]
            modality = "text"
        elif msg_type == "image":
            img_obj = message.get("image") or {}
            text = str(img_obj.get("caption", ""))  # type: ignore[union-attr]
            media_id = str(img_obj.get("id", ""))  # type: ignore[union-attr]
            if media_id:
                file_bytes, mime_type = await download_media_in_memory(media_id)
            modality = "image"
        elif msg_type == "audio":
            aud_obj = message.get("audio") or {}
            media_id = str(aud_obj.get("id", ""))  # type: ignore[union-attr]
            if media_id:
                file_bytes, raw_mime = await download_media_in_memory(media_id)
                mime_type = validate_audio_bytes(file_bytes, raw_mime, "voice.ogg")
            modality = "audio"
        else:
            return

        read_res, _ = await run_read_step(
            text=text,
            file_bytes=file_bytes,
            mime_type=mime_type,
            modality=modality,
        )
        check_res = run_check_rules(read_res)
        rag_ctx = await retrieve_contrastive(f"{read_res.english_summary}\n{read_res.raw_text}".strip())
        target_lang = read_res.language.value if read_res.language.value in {"en", "hi", "te", "ta", "kn", "ml", "bn", "mr", "gu"} else "en"
        judge_res, _ = await run_judge_step(read_res, check_res, rag_ctx, response_language=target_lang)
        extracted = read_result_to_extracted_message(read_res, modality=modality)

        verdict = await judge_with_antigravity(
            extracted=extracted,
            response_language=target_lang,
            read_result=read_res,
            check_result=check_res,
        )
        verdict.judge_result = judge_res
        if verdict.verdict != "SAFE":
            verdict.official_alternative = get_official_alternative(judge_res.matched_pattern_id, check_res.candidate_pattern_tags)
            verdict.incident_kit = build_incident_kit(
                read_res=read_res,
                check_res=check_res,
                matched_pattern_id=judge_res.matched_pattern_id,
                loss_status=IncidentLossStatus.ATTEMPT_ONLY,
            )

        if sender:
            await send_text_message(sender, format_whatsapp_reply(verdict))
            try:
                audio_bytes, audio_mime = await synthesize_regional_tts(verdict.voice_script, target_lang)
                await send_audio_message(sender, audio_bytes, audio_mime)
            except Exception:
                pass
    finally:
        file_bytes = None
        text = ""
        sender = ""


@router.get("/webhook/whatsapp")
async def whatsapp_verify(
    hub_mode: str = Query(default="", alias="hub.mode"),
    hub_verify_token: str = Query(default="", alias="hub.verify_token"),
    hub_challenge: str = Query(default="", alias="hub.challenge"),
) -> Response:
    """Meta WhatsApp Cloud API webhook verification handshake."""
    settings = get_settings()
    if hub_mode == "subscribe" and hmac.compare_digest(hub_verify_token, settings.whatsapp_verify_token):
        return Response(content=hub_challenge, media_type="text/plain")
    raise HTTPException(status_code=403, detail="Invalid WhatsApp webhook verification token.")


@router.post("/webhook/whatsapp")
async def whatsapp_receive(request: Request, background_tasks: BackgroundTasks) -> dict[str, object]:
    """Receive WhatsApp Cloud API webhook, validate HMAC-SHA256, deduplicate wamid, and return 200 immediately."""
    raw_body = await request.body()
    sig = request.headers.get("X-Hub-Signature-256")
    if not verify_whatsapp_signature(raw_body, sig, get_settings().whatsapp_app_secret):
        raise HTTPException(status_code=403, detail="Invalid X-Hub-Signature-256 signature.")

    payload = await request.json()
    queued = 0
    for entry in payload.get("entry") or []:
        for change in entry.get("changes") or []:
            value = change.get("value") or {}
            for msg in value.get("messages") or []:
                wamid = str(msg.get("id") or "")
                if wamid and is_duplicate_wamid(wamid):
                    continue
                background_tasks.add_task(_process_whatsapp_message_ephemeral, msg)
                queued += 1

    return {"status": "accepted", "queued": queued}


class GuardianPairRequest(BaseModel):
    webhook_url: str = Field(min_length=8, max_length=500)
    guardian_label: str = Field(default="Family Guardian", max_length=48)


class GuardianNotifyRequest(BaseModel):
    guardian_token: str = Field(min_length=10)
    verdict: str
    matched_pattern_id: str


@router.post("/api/v1/guardian/pair")
async def pair_guardian(req: GuardianPairRequest) -> dict[str, str]:
    """Issue a stateless HMAC-signed Guardian token stored strictly client-side (zero backend DB)."""
    try:
        token = create_guardian_token(req.webhook_url, req.guardian_label)
        return {
            "guardian_token": token,
            "privacy_notice": "Token is stored only on this device. Alerts share ONLY scam category, severity, and timestamp — never raw messages, screenshots, or phone numbers.",
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/api/v1/guardian/notify")
async def notify_guardian(req: GuardianNotifyRequest) -> dict[str, object]:
    """Fire a strictly metadata-only Guardian alert on high-coercion SCAM verdicts."""
    try:
        return await send_guardian_alert_if_eligible(
            guardian_token=req.guardian_token,
            verdict=req.verdict,
            matched_pattern_id=req.matched_pattern_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Guardian webhook delivery failed: {exc}") from exc


@router.get("/api/v1/guardian/share")
async def get_redacted_share(pattern_id: str = "other_scam") -> dict[str, str]:
    """Return a strictly redacted one-tap `wa.me` Family Alert link."""
    return build_redacted_family_share(pattern_id)
