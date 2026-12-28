"""Voice Explanation · Speak — Multilingual TTS via Google GenAI SDK (in-memory WAV)."""

from __future__ import annotations

import io
import wave
from google import genai
from google.genai import types

from app.config import get_settings
from app.services.agent_judge import LANGUAGE_NAMES


def _pcm_to_wav_bytes(pcm_data: bytes, sample_rate: int = 24000, channels: int = 1, sample_width: int = 2) -> bytes:
    """Wrap raw 16-bit PCM bytes into a standard in-memory WAV container."""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(sample_width)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_data)
    return buf.getvalue()


async def synthesize_speech(text: str, language: str = "en") -> tuple[bytes, str]:
    """
    Generate calm, clear spoken audio in the requested Indian language or English.
    Returns (audio_bytes, media_type) strictly in memory.
    """
    settings = get_settings()
    has_key = bool(settings.gemini_api_key and settings.gemini_api_key != "your_google_ai_studio_api_key_here")
    if not has_key and not settings.google_genai_use_enterprise:
        raise RuntimeError(
            "GEMINI_API_KEY is required for Gemini multilingual TTS. "
            "Configure GEMINI_API_KEY in backend/.env."
        )

    client = (
        genai.Client(vertexai=True)
        if settings.google_genai_use_enterprise
        else genai.Client(api_key=settings.gemini_api_key)
    )

    lang_label = LANGUAGE_NAMES.get(language, "English")
    prompt = (
        f"Speak the following scam-safety explanation calmly, warmly, and clearly in {lang_label}, "
        f"at a steady pace easy for elders and first-time digital users to understand:\n\n{text}"
    )

    response = await client.aio.models.generate_content(
        model=settings.kavach_tts_model,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name="Kore")
                )
            ),
        ),
    )

    for candidate in response.candidates or []:
        for part in candidate.content.parts or []:
            inline = getattr(part, "inline_data", None)
            if inline and inline.data:
                mime = (inline.mime_type or "audio/L16;rate=24000").lower()
                raw_bytes = bytes(inline.data)
                if "wav" in mime:
                    return raw_bytes, "audio/wav"
                if "mp3" in mime or "mpeg" in mime:
                    return raw_bytes, "audio/mpeg"
                # Default: wrap raw L16 PCM (24kHz mono) as WAV in RAM
                return _pcm_to_wav_bytes(raw_bytes), "audio/wav"

    raise RuntimeError("Gemini TTS did not return an audio payload.")
