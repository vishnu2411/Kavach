"""Kavach FastAPI Backend — Privacy-by-Design In-Memory Scam Protection API."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware

from app.api.analyze import router as analyze_router, ws_router
from app.config import get_settings
from app.models.schemas import ScamPattern, SpeakRequest
from app.services.pattern_library import load_scam_patterns
from app.services.tts import synthesize_speech

settings = get_settings()

app = FastAPI(
    title="Kavach API — AI Scam Shield for Bharat",
    description=(
        "Multilingual scam detection & RBI BE(A)WARE proactive response agent powered by "
        "Google GenAI SDK and Google Antigravity SDK. Privacy by design: processed strictly in memory."
    ),
    version="0.2.0",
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


app.include_router(analyze_router)
app.include_router(ws_router)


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
        "version": "0.2.0",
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
