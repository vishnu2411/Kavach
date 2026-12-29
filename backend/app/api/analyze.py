"""In-memory pipeline routes wiring Step 1 (Read) -> Step 2 (Check) -> Step 3 (Judge)."""

from __future__ import annotations

import asyncio
from collections import deque
import json
from collections.abc import AsyncGenerator

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse

from app.core.official_alternatives import get_official_alternative
from app.models.schemas import InputModality, KavachVerdict
from app.schemas.pipeline import CheckResult, IncidentKit, IncidentLossStatus, ReadResult
from app.services.agent_judge import judge_with_antigravity
from app.services.audio_service import validate_audio_bytes
from app.services.check_rules import run_check_rules
from app.services.incident_kit import build_incident_kit
from app.services.judge_service import run_judge_step
from app.services.rag_retriever import retrieve_contrastive
from app.services.read_service import (
    read_result_to_extracted_message,
    run_read_step,
    run_read_thread,
)

router = APIRouter(prefix="/api/v1", tags=["analyze"])


def _infer_modality(text: str, file: UploadFile | None) -> tuple[InputModality, str | None]:
    if file is not None:
        mime = (file.content_type or "").lower()
        if mime.startswith("image/"):
            return "image", mime
        if mime.startswith("audio/"):
            return "audio", mime
        name = (file.filename or "").lower()
        if name.endswith((".png", ".jpg", ".jpeg", ".webp")):
            return "image", "image/png"
        if name.endswith((".mp3", ".wav", ".ogg", ".m4a", ".webm")):
            return "audio", "audio/mpeg"
        raise HTTPException(
            status_code=400,
            detail="Unsupported file type. Please upload a screenshot (PNG/JPG/WEBP) or voice note (WAV/MP3/OGG/M4A/WEBM).",
        )
    stripped = text.strip()
    if stripped.startswith(("http://", "https://", "hxxp://", "hxxps://", "www.")) and " " not in stripped:
        return "url", None
    return "text", None


@router.post("/analyze", response_model=KavachVerdict)
async def analyze_message(
    text: str = Form(default=""),
    response_language: str = Form(default="en"),
    preferred_output_language: str | None = Form(default=None),
    already_paid: bool = Form(default=False),
    file: UploadFile | None = File(default=None),
) -> KavachVerdict:
    """Run the hardened 3-step Kavach pipeline (Read -> Check -> Judge) strictly in memory."""
    target_lang = (preferred_output_language or response_language or "en").strip().lower()
    if not text.strip() and file is None:
        raise HTTPException(status_code=400, detail="Provide SMS/chat text, a link, a screenshot, or a voice note.")

    modality, mime_type = _infer_modality(text, file)
    file_bytes: bytes | None = None
    if file is not None:
        file_bytes = await file.read()
        if len(file_bytes) > 10 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="Uploaded file exceeds 10 MB in-memory limit.")

    try:
        read_res, _ = await run_read_step(
            text=text,
            file_bytes=file_bytes,
            mime_type=mime_type,
            modality=modality,
            already_paid=already_paid,
        )
        check_res = run_check_rules(read_res)
        rag_query = f"{read_res.english_summary}\n{read_res.raw_text}".strip()
        rag_ctx = await retrieve_contrastive(rag_query, k_scam=3, k_safe=2)
        judge_res, _ = await run_judge_step(
            read_res,
            check_res,
            rag_ctx,
            response_language=target_lang,
        )
        extracted = read_result_to_extracted_message(read_res, modality=modality)

        verdict = await judge_with_antigravity(
            extracted=extracted,
            response_language=target_lang,
            read_result=read_res,
            check_result=check_res,
        )
        verdict.rag_context = rag_ctx
        verdict.judge_result = judge_res
        rank = {"SAFE": 0, "SUSPICIOUS": 1, "SCAM": 2}
        if rank[judge_res.verdict.value] > rank[verdict.verdict]:
            verdict.verdict = judge_res.verdict.value  # type: ignore[assignment]
        if verdict.verdict != "SAFE":
            verdict.official_alternative = get_official_alternative(
                judge_res.matched_pattern_id,
                check_res.candidate_pattern_tags,
            )
            verdict.incident_kit = build_incident_kit(
                read_res=read_res,
                check_res=check_res,
                matched_pattern_id=judge_res.matched_pattern_id,
                loss_status=(
                    IncidentLossStatus.MONEY_LOST_OR_OTP_SHARED
                    if already_paid
                    else IncidentLossStatus.ATTEMPT_ONLY
                ),
            )
        return verdict
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {exc}") from exc
    finally:
        file_bytes = None


@router.post("/analyze/stream")
async def analyze_message_stream(
    text: str = Form(default=""),
    response_language: str = Form(default="en"),
    preferred_output_language: str | None = Form(default=None),
    already_paid: bool = Form(default=False),
    file: UploadFile | None = File(default=None),
) -> StreamingResponse:
    """Stream live pipeline step progress (Read -> Check -> Judge) via Server-Sent Events (SSE)."""
    target_lang = (preferred_output_language or response_language or "en").strip().lower()
    if not text.strip() and file is None:
        raise HTTPException(status_code=400, detail="Provide SMS/chat text, a link, a screenshot, or a voice note.")

    modality, mime_type = _infer_modality(text, file)
    file_bytes: bytes | None = await file.read() if file is not None else None
    if file_bytes is not None and len(file_bytes) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Uploaded file exceeds 10 MB in-memory limit.")

    def _sse(event: str, data: dict[str, object]) -> str:
        return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"

    async def event_generator() -> AsyncGenerator[str, None]:
        queue: asyncio.Queue[tuple[str, dict[str, object]] | None] = asyncio.Queue()

        async def push_step(step: str, message: str) -> None:
            await queue.put(("step", {"step": step, "status": "done", "message": message}))

        async def run_pipeline() -> None:
            nonlocal file_bytes
            try:
                await queue.put(("step", {"step": "read", "status": "running", "message": "Reading message and extracting entities..."}))
                read_res, _ = await run_read_step(
                    text=text,
                    file_bytes=file_bytes,
                    mime_type=mime_type,
                    modality=modality,
                    already_paid=already_paid,
                )
                await queue.put((
                    "step",
                    {
                        "step": "read",
                        "status": "done",
                        "message": f"Detected {read_res.language.value} ({read_res.script.value}); extracted entities.",
                    },
                ))
                await queue.put(("step", {"step": "check", "status": "running", "message": "Running 7-group RBI BE(A)WARE rules..."}))
                check_res = run_check_rules(read_res)
                rag_query = f"{read_res.english_summary}\n{read_res.raw_text}".strip()
                rag_ctx = await retrieve_contrastive(rag_query, k_scam=3, k_safe=2)
                await queue.put((
                    "step",
                    {
                        "step": "judge",
                        "status": "running",
                        "message": "Matched historical scam patterns; running RBI Judge...",
                    },
                ))
                judge_res, _ = await run_judge_step(
                    read_res,
                    check_res,
                    rag_ctx,
                    response_language=target_lang,
                )
                extracted = read_result_to_extracted_message(read_res, modality=modality)

                verdict = await judge_with_antigravity(
                    extracted=extracted,
                    response_language=target_lang,
                    on_step=push_step,
                    read_result=read_res,
                    check_result=check_res,
                )
                verdict.rag_context = rag_ctx
                verdict.judge_result = judge_res
                rank = {"SAFE": 0, "SUSPICIOUS": 1, "SCAM": 2}
                if rank[judge_res.verdict.value] > rank[verdict.verdict]:
                    verdict.verdict = judge_res.verdict.value  # type: ignore[assignment]
                if verdict.verdict != "SAFE":
                    verdict.official_alternative = get_official_alternative(
                        judge_res.matched_pattern_id,
                        check_res.candidate_pattern_tags,
                    )
                    verdict.incident_kit = build_incident_kit(
                        read_res=read_res,
                        check_res=check_res,
                        matched_pattern_id=judge_res.matched_pattern_id,
                        loss_status=(
                            IncidentLossStatus.MONEY_LOST_OR_OTP_SHARED
                            if already_paid
                            else IncidentLossStatus.ATTEMPT_ONLY
                        ),
                    )
                await queue.put(("step", {"step": "judge", "status": "done", "message": f"Verdict ready: {verdict.verdict}"}))
                await queue.put(("result", verdict.model_dump()))
            except Exception as exc:
                await queue.put(("error", {"detail": str(exc)}))
            finally:
                file_bytes = None
                await queue.put(None)

        task = asyncio.create_task(run_pipeline())
        try:
            while True:
                try:
                    item = await asyncio.wait_for(queue.get(), timeout=5.0)
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"
                    continue
                if item is None:
                    break
                ev, payload = item
                yield _sse(ev, payload)
        finally:
            if not task.done():
                task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/analyze/audio", response_model=KavachVerdict)
async def analyze_audio_note(
    file: UploadFile = File(...),
    text: str = Form(default=""),
    response_language: str = Form(default="en"),
    already_paid: bool = Form(default=False),
) -> KavachVerdict:
    """Analyze a forwarded WhatsApp/SMS voice note or call recording (<= 5 MB, strictly in memory)."""
    audio_bytes: bytes | None = None
    try:
        audio_bytes = await file.read()
        mime_type = validate_audio_bytes(audio_bytes, file.content_type, file.filename)

        read_res, _ = await run_read_step(
            text=text,
            file_bytes=audio_bytes,
            mime_type=mime_type,
            modality="audio",
            already_paid=already_paid,
        )
        check_res = run_check_rules(read_res)
        rag_query = f"{read_res.english_summary}\n{read_res.raw_text}".strip()
        rag_ctx = await retrieve_contrastive(rag_query, k_scam=3, k_safe=2)
        judge_res, _ = await run_judge_step(read_res, check_res, rag_ctx, response_language=response_language)
        extracted = read_result_to_extracted_message(read_res, modality="audio")

        verdict = await judge_with_antigravity(
            extracted=extracted,
            response_language=response_language,
            read_result=read_res,
            check_result=check_res,
        )
        verdict.rag_context = rag_ctx
        verdict.judge_result = judge_res
        rank = {"SAFE": 0, "SUSPICIOUS": 1, "SCAM": 2}
        if rank[judge_res.verdict.value] > rank[verdict.verdict]:
            verdict.verdict = judge_res.verdict.value  # type: ignore[assignment]
        return verdict
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    finally:
        audio_bytes = None


@router.post("/analyze/thread", response_model=KavachVerdict)
async def analyze_thread(
    messages: list[str] = Form(default=[]),
    files: list[UploadFile] = File(default=[]),
    response_language: str = Form(default="en"),
    already_paid: bool = Form(default=False),
) -> KavachVerdict:
    """Analyze a multi-turn conversation (up to 5 chronological screenshots and/or text turns) in memory."""
    if len(files) > 5 or len(messages) > 5:
        raise HTTPException(status_code=400, detail="Thread analysis supports at most 5 screenshots or 5 messages.")
    if not files and not any(m.strip() for m in messages):
        raise HTTPException(status_code=400, detail="Provide at least one screenshot or message turn.")

    image_buffers: list[tuple[bytes, str]] = []
    try:
        for upload in files:
            raw = await upload.read()
            if len(raw) > 10 * 1024 * 1024:
                raise HTTPException(status_code=413, detail="Each screenshot must be under 10 MB.")
            mime = (upload.content_type or "image/png").lower()
            image_buffers.append((raw, mime))

        read_res, _ = await run_read_thread(
            messages=messages,
            images=image_buffers,
            already_paid=already_paid,
        )
        check_res = run_check_rules(read_res)
        rag_query = f"{read_res.english_summary}\n{read_res.raw_text}".strip()
        rag_ctx = await retrieve_contrastive(rag_query, k_scam=3, k_safe=2)
        judge_res, _ = await run_judge_step(read_res, check_res, rag_ctx, response_language=response_language)
        modality: InputModality = "image" if image_buffers else "text"
        extracted = read_result_to_extracted_message(read_res, modality=modality)

        verdict = await judge_with_antigravity(
            extracted=extracted,
            response_language=response_language,
            read_result=read_res,
            check_result=check_res,
        )
        verdict.rag_context = rag_ctx
        verdict.judge_result = judge_res
        rank = {"SAFE": 0, "SUSPICIOUS": 1, "SCAM": 2}
        if rank[judge_res.verdict.value] > rank[verdict.verdict]:
            verdict.verdict = judge_res.verdict.value  # type: ignore[assignment]
        if verdict.verdict != "SAFE":
            verdict.official_alternative = get_official_alternative(
                judge_res.matched_pattern_id,
                check_res.candidate_pattern_tags,
            )
            verdict.incident_kit = build_incident_kit(
                read_res=read_res,
                check_res=check_res,
                matched_pattern_id=judge_res.matched_pattern_id,
                loss_status=(
                    IncidentLossStatus.MONEY_LOST_OR_OTP_SHARED
                    if already_paid
                    else IncidentLossStatus.ATTEMPT_ONLY
                ),
            )
        return verdict
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    finally:
        image_buffers.clear()


from pydantic import BaseModel as _BaseModel


class IncidentKitRequest(_BaseModel):
    read_result: ReadResult
    check_result: CheckResult | None = None
    matched_pattern_id: str = "other_scam"
    loss_status: IncidentLossStatus = IncidentLossStatus.ATTEMPT_ONLY


@router.post("/incident-kit", response_model=IncidentKit)
async def generate_incident_kit(req: IncidentKitRequest) -> IncidentKit:
    """Dynamically re-route an IncidentKit when the user toggles Yes/No on loss triage (0 LLM calls)."""
    return build_incident_kit(
        read_res=req.read_result,
        check_res=req.check_result,
        matched_pattern_id=req.matched_pattern_id,
        loss_status=req.loss_status,
    )


ws_router = APIRouter(tags=["live-call"])


def _classify_live_call_alert(check_res) -> dict[str, object]:
    codes = {f.code for f in check_res.flags}
    if codes.intersection({"AUTHORITY_IMPERSONATION_COERCION", "VOCAL_COERCION_CUE", "SECRECY_ISOLATION_DEMAND"}):
        return {
            "alert_level": "CRITICAL",
            "matched_pattern_id": "digital_arrest",
            "banner_text": "HANG UP NOW — Fake Police / Digital Arrest Scam",
            "flags": [f.code for f in check_res.flags],
        }
    if "REMOTE_ACCESS_APP_TRAP" in codes:
        return {
            "alert_level": "CRITICAL",
            "matched_pattern_id": "fake_customer_care",
            "banner_text": "HANG UP NOW — Remote Access (AnyDesk/TeamViewer) Scam",
            "flags": [f.code for f in check_res.flags],
        }
    if "OTP_OR_PIN_SOLICITATION" in codes or "UPI_COLLECT_OR_QR_TRAP" in codes:
        return {
            "alert_level": "CRITICAL",
            "matched_pattern_id": "otp_request",
            "banner_text": "HANG UP NOW — Never Share OTP or UPI PIN on a Call",
            "flags": [f.code for f in check_res.flags],
        }
    if check_res.high_severity_triggered:
        return {
            "alert_level": "WARNING",
            "matched_pattern_id": "other_scam",
            "banner_text": "CAUTION — Suspicious Scam Signals Detected on This Call",
            "flags": [f.code for f in check_res.flags],
        }
    return {
        "alert_level": "CLEAR",
        "matched_pattern_id": "safe_legitimate",
        "banner_text": "Listening on speakerphone — no scam cues detected yet.",
        "flags": [],
    }


@ws_router.websocket("/ws/live-call")
async def live_call_guard_ws(websocket: WebSocket) -> None:
    """
    Speakerphone Guard WebSocket:
    Maintains ONLY a transient 2-chunk sliding window strictly in RAM and clears it on disconnect.
    Accepts binary audio chunks (WebM/Opus) or JSON `{"transcript": "..."}` frames.
    """
    await websocket.accept()
    rolling_transcripts: deque[str] = deque(maxlen=2)
    rolling_audio: deque[bytes] = deque(maxlen=2)
    try:
        while True:
            msg = await websocket.receive()
            if msg.get("type") == "websocket.disconnect":
                break

            chunk_text = ""
            chunk_bytes = msg.get("bytes")
            raw_text = msg.get("text")

            if raw_text:
                try:
                    parsed = json.loads(raw_text)
                    chunk_text = str(parsed.get("transcript", "")).strip()
                except Exception:
                    chunk_text = raw_text.strip()
                if chunk_text:
                    rolling_transcripts.append(chunk_text)
                    combined = " ".join(rolling_transcripts)
                    read_res, _ = await run_read_step(text=combined, modality="text")
                    check_res = run_check_rules(read_res)
                    await websocket.send_json(_classify_live_call_alert(check_res))
            elif chunk_bytes:
                rolling_audio.append(chunk_bytes)
                try:
                    read_res, _ = await run_read_step(
                        text=" ".join(rolling_transcripts),
                        file_bytes=chunk_bytes,
                        mime_type="audio/webm",
                        modality="audio",
                    )
                    if read_res.raw_text:
                        rolling_transcripts.append(read_res.raw_text)
                    check_res = run_check_rules(read_res)
                    await websocket.send_json(_classify_live_call_alert(check_res))
                except RuntimeError:
                    await websocket.send_json({
                        "alert_level": "CLEAR",
                        "matched_pattern_id": "safe_legitimate",
                        "banner_text": "Audio chunk received (configure GEMINI_API_KEY for live audio transcription).",
                        "flags": [],
                    })
    except WebSocketDisconnect:
        pass
    finally:
        rolling_transcripts.clear()
        rolling_audio.clear()
