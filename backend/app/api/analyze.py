"""In-memory pipeline routes wiring Step 1 (Read) -> Step 2 (Check) -> Step 3 (Judge)."""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncGenerator

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import StreamingResponse

from app.models.schemas import InputModality, KavachVerdict
from app.services.agent_judge import judge_with_antigravity
from app.services.audio_service import validate_audio_bytes
from app.services.check_rules import run_check_rules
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
    already_paid: bool = Form(default=False),
    file: UploadFile | None = File(default=None),
) -> KavachVerdict:
    """Run the hardened 3-step Kavach pipeline (Read -> Check -> Judge) strictly in memory."""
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
            response_language=response_language,
        )
        extracted = read_result_to_extracted_message(read_res, modality=modality)

        verdict = await judge_with_antigravity(
            extracted=extracted,
            response_language=response_language,
            read_result=read_res,
            check_result=check_res,
        )
        verdict.rag_context = rag_ctx
        verdict.judge_result = judge_res
        # Enforce calibrated JudgeResult verdict if stricter than Antigravity's
        rank = {"SAFE": 0, "SUSPICIOUS": 1, "SCAM": 2}
        if rank[judge_res.verdict.value] > rank[verdict.verdict]:
            verdict.verdict = judge_res.verdict.value  # type: ignore[assignment]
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
    already_paid: bool = Form(default=False),
    file: UploadFile | None = File(default=None),
) -> StreamingResponse:
    """Stream live pipeline step progress (Read -> Check -> Judge) via Server-Sent Events (SSE)."""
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
                judge_res, _ = await run_judge_step(
                    read_res,
                    check_res,
                    rag_ctx,
                    response_language=response_language,
                )
                extracted = read_result_to_extracted_message(read_res, modality=modality)

                verdict = await judge_with_antigravity(
                    extracted=extracted,
                    response_language=response_language,
                    on_step=push_step,
                    read_result=read_res,
                    check_result=check_res,
                )
                verdict.rag_context = rag_ctx
                verdict.judge_result = judge_res
                rank = {"SAFE": 0, "SUSPICIOUS": 1, "SCAM": 2}
                if rank[judge_res.verdict.value] > rank[verdict.verdict]:
                    verdict.verdict = judge_res.verdict.value  # type: ignore[assignment]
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
                item = await queue.get()
                if item is None:
                    break
                ev, payload = item
                yield _sse(ev, payload)
        finally:
            await task

    return StreamingResponse(event_generator(), media_type="text/event-stream")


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
        return verdict
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    finally:
        image_buffers.clear()
