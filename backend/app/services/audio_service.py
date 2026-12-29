"""In-memory Audio Validation & Vocal Coercion Screening (strictly <= 5 MB, zero disk writes)."""

from __future__ import annotations

import io
import re

MAX_AUDIO_BYTES = 5 * 1024 * 1024  # 5 MB in-memory cap (~120s voice note)

ALLOWED_AUDIO_MIMES: dict[str, str] = {
    "audio/ogg": "audio/ogg",
    "audio/opus": "audio/ogg",
    "audio/mpeg": "audio/mpeg",
    "audio/mp3": "audio/mpeg",
    "audio/wav": "audio/wav",
    "audio/x-wav": "audio/wav",
    "audio/mp4": "audio/mp4",
    "audio/m4a": "audio/mp4",
    "audio/x-m4a": "audio/mp4",
    "audio/webm": "audio/webm",
}

EXTENSION_TO_MIME: dict[str, str] = {
    ".ogg": "audio/ogg",
    ".opus": "audio/ogg",
    ".mp3": "audio/mpeg",
    ".wav": "audio/wav",
    ".mp4": "audio/mp4",
    ".m4a": "audio/mp4",
    ".webm": "audio/webm",
}

VOCAL_COERCION_RE = re.compile(
    r"call\s+mat\s+kaat(na|o)|phone\s+mat\s+rakh(na|o)|stay\s+on\s+(the\s+)?(video\s+)?call|"
    r"do\s+not\s+(hang\s+up|cut\s+the\s+call|disconnect)|police\s+headquarters|"
    r"कॉल\s+मत\s+काटना|फोन\s+मत\s+रखना|కాల్\s+కట్\s+చేయవద్దు",
    re.IGNORECASE,
)


def validate_audio_bytes(
    data: bytes,
    content_type: str | None = None,
    filename: str | None = None,
) -> str:
    """
    Validate uploaded audio strictly in RAM via io.BytesIO:
    - Non-empty and <= 5 MB
    - Allowed audio MIME type (or verified extension)
    Returns canonical MIME type string.
    """
    if not data:
        raise ValueError("Uploaded audio file is empty.")
    if len(data) > MAX_AUDIO_BYTES:
        raise ValueError(
            f"Audio exceeds {MAX_AUDIO_BYTES // (1024 * 1024)} MB in-memory limit "
            f"(received {len(data) / (1024 * 1024):.2f} MB)."
        )

    # Validate readable in-memory buffer
    buf = io.BytesIO(data)
    _ = buf.read(16)
    buf.close()

    base_mime = (content_type or "").split(";", 1)[0].strip().lower()
    if base_mime in ALLOWED_AUDIO_MIMES:
        return ALLOWED_AUDIO_MIMES[base_mime]

    lower_name = (filename or "").strip().lower()
    for ext, mapped in EXTENSION_TO_MIME.items():
        if lower_name.endswith(ext):
            return mapped

    raise ValueError(
        "Unsupported audio format. Allowed formats: OGG (WhatsApp voice note), MP3, WAV, M4A/MP4, WEBM."
    )


def has_vocal_coercion_cue(transcript: str) -> bool:
    """Return True if transcript exhibits spoken digital-arrest/call-coercion cues."""
    return bool(VOCAL_COERCION_RE.search(transcript))
