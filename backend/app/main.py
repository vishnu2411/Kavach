"""Kavach FastAPI Backend — Privacy-by-Design In-Memory Scam Protection API."""

from __future__ import annotations

from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.analyze import router as analyze_router, ws_router
from app.api.tts import router as tts_router
from app.api.whatsapp_webhook import router as whatsapp_router
from app.config import get_settings
from app.models.schemas import ScamPattern
from app.services.pattern_library import load_scam_patterns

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


class PrivacyHeadersMiddleware:
    """Pure-ASGI middleware so StreamingResponse (SSE) is never buffered by BaseHTTPMiddleware."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_with_privacy_headers(message):
            if message["type"] == "http.response.start":
                headers = list(message.get("headers", []))
                existing = {k.lower() for k, _ in headers}
                if b"cache-control" not in existing:
                    headers.append((b"cache-control", b"no-store, no-cache, must-revalidate"))
                headers.append((b"pragma", b"no-cache"))
                headers.append((b"x-kavach-privacy", b"in-memory-zero-storage"))
                message = {**message, "headers": headers}
            await send(message)

        await self.app(scope, receive, send_with_privacy_headers)


app.add_middleware(PrivacyHeadersMiddleware)


app.include_router(analyze_router)
app.include_router(ws_router)
app.include_router(tts_router)
app.include_router(whatsapp_router)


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


# Serve built React SPA when running inside Cloud Run container (/app/static)
_STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
if _STATIC_DIR.is_dir():
    _ASSETS_DIR = _STATIC_DIR / "assets"
    if _ASSETS_DIR.is_dir():
        app.mount("/assets", StaticFiles(directory=str(_ASSETS_DIR)), name="assets")
    _SAMPLES_DIR = _STATIC_DIR / "samples"
    if _SAMPLES_DIR.is_dir():
        app.mount("/samples", StaticFiles(directory=str(_SAMPLES_DIR)), name="samples")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        candidate = _STATIC_DIR / full_path
        if full_path and candidate.is_file():
            return FileResponse(str(candidate))
        return FileResponse(str(_STATIC_DIR / "index.html"))
