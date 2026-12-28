"""Voice Explanation · Speak — Multilingual TTS via Google GenAI Interactions API (in-memory WAV)."""

from __future__ import annotations

import asyncio
import base64
import io
import wave
from google import genai
from google.genai import types

from app.config import get_settings
from app.services.agent_judge import LANGUAGE_NAMES


def _pcm_to_wav_bytes(
    pcm_data: bytes,
    sample_rate: int = 24000,
    channels: int = 1,
    sample_width: int = 2,
) -> bytes:
    """Wrap raw 16-bit PCM bytes into a standard in-memory WAV container."""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(sample_width)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_data)
    return buf.getvalue()


def _decode_audio_payload(data: bytes | str) -> bytes:
    if isinstance(data, bytes):
        return data
    return base64.b64decode(data)


async def synthesize_speech(text: str, language: str = "en") -> tuple[bytes, str]:
    """
    Generate calm, clear spoken audio in the requested Indian language or English
    using Gemini Omni via the Interactions API (strictly in memory).
    Returns (audio_bytes, media_type).
    """
    settings = get_settings()
    has_key = bool(
        settings.gemini_api_key
        and settings.gemini_api_key != "your_google_ai_studio_api_key_here"
    )
    if not has_key and not settings.google_genai_use_enterprise:
        raise RuntimeError(
            "GEMINI_API_KEY is required for Gemini multilingual TTS. "
            "Configure GEMINI_API_KEY in backend/.env."
        )

    http_opts = types.HttpOptions(api_version="v1beta")
    client = (
        genai.Client(vertexai=True, http_options=http_opts)
        if settings.google_genai_use_enterprise
        else genai.Client(api_key=settings.gemini_api_key, http_options=http_opts)
    )

    lang_label = LANGUAGE_NAMES.get(language, "English")
    prompt = (
        f"Read the following scam-safety explanation aloud calmly, warmly, and clearly in {lang_label}, "
        f"at a steady pace easy for elders and first-time digital users to understand. "
        f"Speak ONLY the message below without adding extra commentary:\n\n{text}"
    )

    tts_model = settings.kavach_tts_model
    if tts_model in ("gemini-3.8-flash-lite-tts", "gemini-3.8-flash-tts"):
        tts_model = "gemini-omni-1.2-flash"

    try:
        interaction = await asyncio.wait_for(
            client.aio.interactions.create(
                model=tts_model,
                input=prompt,
                response_modalities=["audio"],
            ),
            timeout=15.0,
        )
    except asyncio.TimeoutError as exc:
        raise RuntimeError("Gemini TTS timed out; falling back to browser voice.") from exc

    audio_content = getattr(interaction, "output_audio", None)
    candidates: list[object] = []
    if audio_content is not None:
        candidates.append(audio_content)

    for step in getattr(interaction, "steps", None) or []:
        content = getattr(step, "content", None)
        if isinstance(content, list):
            candidates.extend(content)
        elif content is not None:
            candidates.append(content)

    def _get(obj: object, key: str) -> object:
        if isinstance(obj, dict):
            return obj.get(key)
        return getattr(obj, key, None)

    for item in candidates:
        item_type = str(_get(item, "type") or "").lower()
        mime = str(_get(item, "mime_type") or "").lower()
        data = _get(item, "data")
        if data and (item_type == "audio" or mime.startswith("audio/") or item is audio_content):
            raw_bytes = _decode_audio_payload(data)  # type: ignore[arg-type]
            if "wav" in mime:
                return raw_bytes, "audio/wav"
            if "mp3" in mime or "mpeg" in mime:
                return raw_bytes, "audio/mpeg"
            if "ogg" in mime:
                return raw_bytes, "audio/ogg"
            # Wrap raw L16 PCM (24kHz mono) as WAV in RAM
            return _pcm_to_wav_bytes(raw_bytes), "audio/wav"

    raise RuntimeError("Gemini TTS did not return an audio payload.")
