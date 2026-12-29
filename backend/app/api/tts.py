"""Stateless Regional TTS API routes (`POST /api/v1/tts` and `POST /api/v1/speak`)."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, Field

from app.services.tts_service import MAX_TTS_CHARS, synthesize_regional_tts

router = APIRouter(tags=["tts"])


class TtsRequest(BaseModel):
    text: str = Field(min_length=1, max_length=MAX_TTS_CHARS)
    language: str = Field(default="en", description="BCP-47 short code: en, hi, te, ta, kn, ml, bn, mr, gu.")


async def _handle_tts(req: TtsRequest) -> Response:
    try:
        audio_bytes, media_type = await synthesize_regional_tts(req.text, req.language)
        return Response(
            content=audio_bytes,
            media_type=media_type,
            headers={"Cache-Control": "no-store, no-cache, must-revalidate"},
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"TTS synthesis failed: {exc}") from exc


@router.post("/api/v1/tts")
async def tts_endpoint(req: TtsRequest) -> Response:
    """Stream in-memory MP3/WAV regional audio (<= 600 chars, Cache-Control: no-store)."""
    return await _handle_tts(req)


@router.post("/tts")
async def tts_root_alias(req: TtsRequest) -> Response:
    """Root `/tts` alias for compatibility with Task 4 plan."""
    return await _handle_tts(req)


@router.post("/api/v1/speak")
async def speak_compat_endpoint(req: TtsRequest) -> Response:
    """Backward-compatible `/api/v1/speak` route."""
    return await _handle_tts(req)
