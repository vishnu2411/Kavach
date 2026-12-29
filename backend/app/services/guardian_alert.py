"""Zero-Knowledge, Metadata-Only 'Guardian Alerts' for Elderly Users (Zero PII / Zero Storage)."""

from __future__ import annotations

import base64
from datetime import datetime, timezone
import hashlib
import hmac
import json
from urllib.parse import quote

import httpx
from pydantic import BaseModel, ConfigDict, Field

from app.config import get_settings
from app.core.pattern_library import get_pattern_card

HIGH_COERCION_PATTERNS: frozenset[str] = frozenset({
    "digital_arrest",
    "sextortion",
    "family_emergency",
    "fake_customer_care",
})


class GuardianAlertPayload(BaseModel):
    """Strictly metadata-only alert — explicitly omits raw message text, screenshots, audio, UPIs, and phones."""

    model_config = ConfigDict(extra="forbid")

    timestamp: str = Field(description="ISO-8601 UTC timestamp.")
    severity: str = Field(default="HIGH")
    category_label: str = Field(max_length=140)


def build_metadata_only_payload(matched_pattern_id: str, severity: str = "HIGH") -> GuardianAlertPayload:
    """Construct a strict metadata-only alert payload containing ONLY {timestamp, severity, category_label}."""
    card = get_pattern_card(matched_pattern_id)
    return GuardianAlertPayload(
        timestamp=datetime.now(timezone.utc).isoformat(),
        severity=severity,
        category_label=card.title,
    )


def build_redacted_family_share(matched_pattern_id: str) -> dict[str, str]:
    """
    Build a stateless one-tap WhatsApp `wa.me` share link with strictly redacted category-only text.
    Never includes raw SMS text, phone numbers, UPI IDs, URLs, or sextortion content.
    """
    card = get_pattern_card(matched_pattern_id)
    redacted_text = (
        f"Kavach Warning: A high-confidence '{card.title}' scam was just detected on my phone. "
        f"Please call me right now to double-check before I transfer any money or share any code."
    )
    return {
        "category_label": card.title,
        "redacted_text": redacted_text,
        "whatsapp_share_url": f"https://wa.me/?text={quote(redacted_text)}",
    }


def _sign_bytes(data: bytes) -> str:
    secret = get_settings().guardian_token_secret.encode("utf-8")
    return hmac.new(secret, data, hashlib.sha256).hexdigest()


def create_guardian_token(webhook_url: str, guardian_label: str = "Family Guardian") -> str:
    """
    Create a stateless HMAC-signed Guardian token held exclusively in the user's browser `localStorage`.
    Zero backend database persistence.
    """
    cleaned_url = webhook_url.strip()
    if not cleaned_url.startswith(("https://", "http://")):
        raise ValueError("Guardian webhook URL must start with https:// or http://.")
    payload = json.dumps(
        {"url": cleaned_url, "label": guardian_label.strip()[:48]},
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    b64 = base64.urlsafe_b64encode(payload).decode("ascii")
    sig = _sign_bytes(payload)
    return f"{b64}.{sig}"


def decode_guardian_token(token: str) -> dict[str, str]:
    """Verify HMAC signature and decode a stateless Guardian token."""
    if "." not in token:
        raise ValueError("Malformed Guardian token.")
    b64, sig = token.rsplit(".", 1)
    try:
        payload = base64.urlsafe_b64decode(b64.encode("ascii"))
    except Exception as exc:
        raise ValueError("Invalid Guardian token encoding.") from exc
    expected = _sign_bytes(payload)
    if not hmac.compare_digest(sig, expected):
        raise ValueError("Invalid Guardian token signature.")
    data = json.loads(payload.decode("utf-8"))
    return {"url": str(data["url"]), "label": str(data.get("label", "Family Guardian"))}


async def send_guardian_alert_if_eligible(
    *,
    guardian_token: str,
    verdict: str,
    matched_pattern_id: str,
) -> dict[str, object]:
    """
    Dispatch a strictly metadata-only Guardian webhook alert ONLY when:
    - verdict == 'SCAM' AND matched_pattern_id in HIGH_COERCION_PATTERNS.
    """
    if verdict != "SCAM" or matched_pattern_id not in HIGH_COERCION_PATTERNS:
        return {"sent": False, "reason": "Not a high-coercion SCAM pattern."}

    decoded = decode_guardian_token(guardian_token)
    alert_payload = build_metadata_only_payload(matched_pattern_id, severity="HIGH")
    async with httpx.AsyncClient(timeout=8.0) as client:
        res = await client.post(decoded["url"], json=alert_payload.model_dump())
        res.raise_for_status()
    return {"sent": True, "payload": alert_payload.model_dump()}
