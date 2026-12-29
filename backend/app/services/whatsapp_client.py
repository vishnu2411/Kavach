"""Stateless Async Meta WhatsApp Cloud API Client (strictly in-memory BytesIO, zero disk tempfiles)."""

from __future__ import annotations

import io
import httpx

from app.config import get_settings
from app.models.schemas import KavachVerdict
from app.services.guardian_alert import build_redacted_family_share

GRAPH_API_BASE = "https://graph.facebook.com/v21.0"


def format_whatsapp_reply(verdict: KavachVerdict) -> str:
    """Format a concise, mobile-friendly WhatsApp verdict reply with max 3 bullets & redacted family alert."""
    emoji = "🚨" if verdict.verdict == "SCAM" else ("⚠️" if verdict.verdict == "SUSPICIOUS" else "✅")
    lines = [
        f"{emoji} *KAVACH VERDICT: {verdict.verdict}* ({verdict.confidence}% confidence)",
        f"*{verdict.headline}*",
        "",
        "*Why:*",
    ]
    for reason in verdict.reasons[:3]:
        lines.append(f"• {reason}")

    lines.append("")
    lines.append("*Do Now (RBI Guidelines):*")
    for step in verdict.proactive_response.do_now_steps[:3]:
        lines.append(f"• {step}")

    if verdict.verdict != "SAFE":
        pattern_id = verdict.judge_result.matched_pattern_id if verdict.judge_result else "other_scam"
        share = build_redacted_family_share(pattern_id)
        lines.extend([
            "",
            "📞 *Lost money or shared OTP?* Call *1930* immediately & report at cybercrime.gov.in (within 5 calendar days).",
            "🛡️ *No money lost?* Report the scammer on Sanchar Saathi Chakshu: sancharsaathi.gov.in",
            f"👨‍👩‍👧 *Alert Family (private, redacted):* {share['whatsapp_share_url']}",
        ])

    return "\n".join(lines)


async def download_media_in_memory(media_id: str) -> tuple[bytes, str]:
    """Fetch temporary WhatsApp media bytes strictly into io.BytesIO (zero disk writes)."""
    settings = get_settings()
    if not settings.whatsapp_access_token:
        raise RuntimeError("WHATSAPP_ACCESS_TOKEN is not configured.")

    headers = {"Authorization": f"Bearer {settings.whatsapp_access_token}"}
    async with httpx.AsyncClient(timeout=15.0) as client:
        meta_res = await client.get(f"{GRAPH_API_BASE}/{media_id}", headers=headers)
        meta_res.raise_for_status()
        meta = meta_res.json()
        media_url = meta["url"]
        mime_type = str(meta.get("mime_type") or "application/octet-stream")

        bin_res = await client.get(media_url, headers=headers)
        bin_res.raise_for_status()
        buf = io.BytesIO(bin_res.content)
        raw = buf.getvalue()
        buf.close()
        return raw, mime_type


async def send_text_message(to_phone: str, body: str) -> None:
    """Send a stateless text reply via WhatsApp Cloud API."""
    settings = get_settings()
    if not settings.whatsapp_access_token or not settings.whatsapp_phone_number_id:
        return
    headers = {
        "Authorization": f"Bearer {settings.whatsapp_access_token}",
        "Content-Type": "application/json",
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": to_phone,
        "type": "text",
        "text": {"preview_url": False, "body": body[:4000]},
    }
    async with httpx.AsyncClient(timeout=12.0) as client:
        res = await client.post(
            f"{GRAPH_API_BASE}/{settings.whatsapp_phone_number_id}/messages",
            headers=headers,
            json=payload,
        )
        res.raise_for_status()


async def send_audio_message(to_phone: str, audio_bytes: bytes, mime_type: str = "audio/mpeg") -> None:
    """Upload ephemeral in-memory TTS audio to WhatsApp Media API and send as voice note."""
    settings = get_settings()
    if not settings.whatsapp_access_token or not settings.whatsapp_phone_number_id:
        return
    headers = {"Authorization": f"Bearer {settings.whatsapp_access_token}"}
    async with httpx.AsyncClient(timeout=15.0) as client:
        upload = await client.post(
            f"{GRAPH_API_BASE}/{settings.whatsapp_phone_number_id}/media",
            headers=headers,
            data={"messaging_product": "whatsapp", "type": mime_type},
            files={"file": ("kavach_alert.mp3", io.BytesIO(audio_bytes), mime_type)},
        )
        upload.raise_for_status()
        media_id = upload.json()["id"]

        msg = await client.post(
            f"{GRAPH_API_BASE}/{settings.whatsapp_phone_number_id}/messages",
            headers={**headers, "Content-Type": "application/json"},
            json={
                "messaging_product": "whatsapp",
                "to": to_phone,
                "type": "audio",
                "audio": {"id": media_id},
            },
        )
        msg.raise_for_status()
