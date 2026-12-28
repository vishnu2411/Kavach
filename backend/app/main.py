"""Kavach FastAPI Backend — Privacy-by-Design In-Memory Scam Protection API."""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncGenerator

from fastapi import FastAPI, File, Form, HTTPException, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from app.config import get_settings
from app.models.schemas import InputModality, KavachVerdict, ScamPattern, SpeakRequest
from app.services.agent_judge import judge_with_antigravity
from app.services.pattern_library import load_scam_patterns
from app.services.reader import extract_message
from app.services.tts import synthesize_speech

settings = get_settings()

app = FastAPI(
    title="Kavach API — AI Scam Shield for Bharat",
    description=(
        "Multilingual scam detection & RBI BE(A)WARE proactive response agent powered by "
        "Google GenAI SDK and Google Antigravity SDK. Privacy by design: processed strictly in memory."
    ),
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_privacy_headers(request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["X-Kavach-Privacy"] = "in-memory-zero-storage"
    return response


def _infer_modality(text: str, file: UploadFile | None) -> tuple[InputModality, str | None]:
    if file is not None:
        mime = (file.content_type or "").lower()
        if mime.startswith("image/"):
            return "image", mime
        if mime.startswith("audio/"):
            return "audio", mime
        # Fallback by extension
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
    if stripped.startswith(("http://", "https://", "www.")) and " " not in stripped:
        return "url", None
    return "text", None


@app.get("/api/v1/health")
async def health_check() -> dict[str, object]:
    cfg = get_settings()
    live_configured = bool(
        (cfg.gemini_api_key and cfg.gemini_api_key != "your_google_ai_studio_api_key_here")
        or cfg.google_genai_use_enterprise
    )
    return {
        "status": "ok",
        "service": "kavach",
        "privacy_mode": "in-memory-zero-storage",
        "live_ai_configured": live_configured,
        "rbi_patterns_loaded": len(load_scam_patterns()),
        "models": {
            "reader": cfg.kavach_reader_model,
            "judge": cfg.kavach_judge_model,
            "tts": cfg.kavach_tts_model,
        },
    }


@app.get("/api/v1/patterns", response_model=list[ScamPattern])
async def list_rbi_patterns() -> list[ScamPattern]:
    """Return the curated RBI BE(A)WARE scam pattern library."""
    return load_scam_patterns()


@app.post("/api/v1/analyze", response_model=KavachVerdict)
async def analyze_message(
    text: str = Form(default=""),
    response_language: str = Form(default="en"),
    already_paid: bool = Form(default=False),
    file: UploadFile | None = File(default=None),
) -> KavachVerdict:
    """Run the 3-step Kavach pipeline (Read -> Check -> Judge) strictly in memory."""
    if not text.strip() and file is None:
        raise HTTPException(status_code=400, detail="Provide SMS/chat text, a link, a screenshot, or a voice note.")

    modality, mime_type = _infer_modality(text, file)
    file_bytes: bytes | None = None
    if file is not None:
        file_bytes = await file.read()
        if len(file_bytes) > 10 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="Uploaded file exceeds 10 MB in-memory limit.")

    try:
        extracted, _ = await extract_message(
            text=text,
            file_bytes=file_bytes,
            mime_type=mime_type,
            modality=modality,
            already_paid=already_paid,
        )
        verdict = await judge_with_antigravity(
            extracted=extracted,
            response_language=response_language,
        )
        return verdict
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {exc}") from exc
    finally:
        # Explicit reference release for strict in-memory hygiene
        file_bytes = None


@app.post("/api/v1/analyze/stream")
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
                extracted, _ = await extract_message(
                    text=text,
                    file_bytes=file_bytes,
                    mime_type=mime_type,
                    modality=modality,
                    already_paid=already_paid,
                )
                await queue.put(("step", {"step": "read", "status": "done", "message": f"Detected {extracted.detected_language}; extracted entities."}))
                await queue.put(("step", {"step": "check", "status": "running", "message": "Running RBI BE(A)WARE deterministic rules..."}))

                verdict = await judge_with_antigravity(
                    extracted=extracted,
                    response_language=response_language,
                    on_step=push_step,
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
                item = await queue.get()
                if item is None:
                    break
                ev, payload = item
                yield _sse(ev, payload)
        finally:
            await task

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@app.post("/api/v1/speak")
async def speak_verdict(req: SpeakRequest) -> Response:
    """Synthesize spoken explanation in Telugu, Hindi, English, or other Indian languages in memory."""
    try:
        audio_bytes, media_type = await synthesize_speech(req.text, req.language)
        return Response(content=audio_bytes, media_type=media_type)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"TTS synthesis failed: {exc}") from exc
