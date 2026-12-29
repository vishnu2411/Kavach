"""Stateless Pluggable Regional TTS Service (Sarvam Bulbul / Google Cloud TTS / Gemini fallback)."""

from __future__ import annotations

import base64
import io
import re
from abc import ABC, abstractmethod

import edge_tts
import httpx

from app.config import get_settings
from app.services.tts import synthesize_speech as _gemini_fallback_tts

MAX_TTS_CHARS = 600

# Voice & BCP-47 locale map for all supported Indian languages
LANGUAGE_TTS_MAP: dict[str, dict[str, str]] = {
    "en": {"locale": "en-IN", "edge_voice": "en-IN-NeerjaNeural", "gcloud_voice": "en-IN-Neural2-A", "sarvam_speaker": "anushka"},
    "hi": {"locale": "hi-IN", "edge_voice": "hi-IN-SwaraNeural", "gcloud_voice": "hi-IN-Neural2-A", "sarvam_speaker": "anushka"},
    "te": {"locale": "te-IN", "edge_voice": "te-IN-ShrutiNeural", "gcloud_voice": "te-IN-Standard-A", "sarvam_speaker": "manisha"},
    "ta": {"locale": "ta-IN", "edge_voice": "ta-IN-PallaviNeural", "gcloud_voice": "ta-IN-Neural2-A", "sarvam_speaker": "vidya"},
    "kn": {"locale": "kn-IN", "edge_voice": "kn-IN-SapnaNeural", "gcloud_voice": "kn-IN-Standard-A", "sarvam_speaker": "arya"},
    "ml": {"locale": "ml-IN", "edge_voice": "ml-IN-SobhanaNeural", "gcloud_voice": "ml-IN-Standard-A", "sarvam_speaker": "manisha"},
    "bn": {"locale": "bn-IN", "edge_voice": "bn-IN-TanishaaNeural", "gcloud_voice": "bn-IN-Standard-A", "sarvam_speaker": "anushka"},
    "mr": {"locale": "mr-IN", "edge_voice": "mr-IN-AarohiNeural", "gcloud_voice": "mr-IN-Standard-A", "sarvam_speaker": "anushka"},
    "gu": {"locale": "gu-IN", "edge_voice": "gu-IN-DhwaniNeural", "gcloud_voice": "gu-IN-Standard-A", "sarvam_speaker": "anushka"},
}

_URL_STRIP_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
_WHITESPACE_RE = re.compile(r"\s+")


def format_speech_text(text: str, language: str = "en") -> str:
    """
    Prepare concise, speech-friendly text strictly capped at <= 600 chars:
    - Strips raw URLs & markdown bullets
    - Formats `1930` as clear spoken digits ('one nine three zero' in English, '1 9 3 0' in regional)
    - Keeps Indian English loanwords ('OTP', 'UPI PIN', 'KYC', 'AnyDesk') crisp
    """
    cleaned = _URL_STRIP_RE.sub("", text or "")
    cleaned = cleaned.replace("*", "").replace("#", "").replace("`", "")
    cleaned = _WHITESPACE_RE.sub(" ", cleaned).strip()

    if language == "en":
        cleaned = re.sub(r"\b1930\b", "one nine three zero", cleaned)
    else:
        cleaned = re.sub(r"\b1930\b", "1 9 3 0", cleaned)

    if len(cleaned) > MAX_TTS_CHARS:
        cleaned = cleaned[: MAX_TTS_CHARS - 3].rstrip() + "..."
    return cleaned


class TTSProvider(ABC):
    @abstractmethod
    async def synthesize(self, text: str, language: str) -> tuple[bytes, str]:
        """Return (audio_bytes, media_type) strictly in memory."""


class SarvamTTSProvider(TTSProvider):
    """Sarvam AI Bulbul TTS provider trained for Indian prosody & code-mixed speech."""

    def __init__(self, api_key: str) -> None:
        self._api_key = api_key

    async def synthesize(self, text: str, language: str) -> tuple[bytes, str]:
        meta = LANGUAGE_TTS_MAP.get(language, LANGUAGE_TTS_MAP["en"])
        payload = {
            "inputs": [text],
            "target_language_code": meta["locale"],
            "speaker": meta["sarvam_speaker"],
            "model": "bulbul:v2",
            "enable_preprocessing": True,
        }
        async with httpx.AsyncClient(timeout=12.0) as client:
            res = await client.post(
                "https://api.sarvam.ai/text-to-speech",
                headers={"api-subscription-key": self._api_key, "Content-Type": "application/json"},
                json=payload,
            )
            res.raise_for_status()
            data = res.json()
            audios = data.get("audios") or []
            if not audios:
                raise RuntimeError("Sarvam TTS returned no audio.")
            return base64.b64decode(audios[0]), "audio/wav"


class GoogleCloudTTSProvider(TTSProvider):
    """Google Cloud Text-to-Speech returning compact MP3 (< 80 KB) for 4G Android phones."""

    def __init__(self, api_key: str) -> None:
        self._api_key = api_key

    async def synthesize(self, text: str, language: str) -> tuple[bytes, str]:
        meta = LANGUAGE_TTS_MAP.get(language, LANGUAGE_TTS_MAP["en"])
        payload = {
            "input": {"text": text},
            "voice": {"languageCode": meta["locale"], "name": meta["gcloud_voice"]},
            "audioConfig": {"audioEncoding": "MP3", "speakingRate": 0.94},
        }
        async with httpx.AsyncClient(timeout=12.0) as client:
            res = await client.post(
                f"https://texttospeech.googleapis.com/v1/text:synthesize?key={self._api_key}",
                json=payload,
            )
            res.raise_for_status()
            b64 = res.json().get("audioContent")
            if not b64:
                raise RuntimeError("Google Cloud TTS returned no audioContent.")
            return base64.b64decode(b64), "audio/mpeg"


class EdgeNeuralTTSProvider(TTSProvider):
    """Free Indian Neural TTS via edge-tts returning compact in-memory MP3 (< 60 KB, zero API credits)."""

    async def synthesize(self, text: str, language: str) -> tuple[bytes, str]:
        meta = LANGUAGE_TTS_MAP.get(language, LANGUAGE_TTS_MAP["en"])
        voice = meta["edge_voice"]
        communicator = edge_tts.Communicate(text=text, voice=voice, rate="-6%")
        buf = io.BytesIO()
        async for chunk in communicator.stream():
            if chunk.get("type") == "audio" and chunk.get("data"):
                buf.write(chunk["data"])
        audio_bytes = buf.getvalue()
        buf.close()
        if not audio_bytes:
            raise RuntimeError(f"Edge Neural TTS returned empty audio for {voice}.")
        return audio_bytes, "audio/mpeg"


class GeminiFallbackTTSProvider(TTSProvider):
    async def synthesize(self, text: str, language: str) -> tuple[bytes, str]:
        return await _gemini_fallback_tts(text, language)


def get_active_tts_provider() -> TTSProvider:
    settings = get_settings()
    if settings.sarvam_api_key:
        return SarvamTTSProvider(settings.sarvam_api_key)
    if settings.google_cloud_tts_api_key:
        return GoogleCloudTTSProvider(settings.google_cloud_tts_api_key)
    return EdgeNeuralTTSProvider()


async def synthesize_regional_tts(text: str, language: str = "en") -> tuple[bytes, str]:
    """Format speech text (<= 600 chars) and synthesize via configured TTSProvider in RAM."""
    speech_text = format_speech_text(text, language=language)
    if not speech_text:
        raise ValueError("TTS text cannot be empty after formatting.")
    provider = get_active_tts_provider()
    return await provider.synthesize(speech_text, language)
