"""4 focused offline unit tests for Final Phase 1: WhatsApp webhook & Zero-PII Guardian alerts (0 API credits)."""

import hashlib
import hmac
import json
import pytest
from fastapi.testclient import TestClient

from app.api.whatsapp_webhook import is_duplicate_wamid, verify_whatsapp_signature
from app.main import app
from app.services.guardian_alert import (
    build_metadata_only_payload,
    build_redacted_family_share,
    create_guardian_token,
    decode_guardian_token,
)

client = TestClient(app)


def test_guardian_metadata_payload_contains_zero_pii():
    payload = build_metadata_only_payload("digital_arrest", severity="HIGH")
    dumped = payload.model_dump()
    assert set(dumped.keys()) == {"timestamp", "severity", "category_label"}
    serialized = json.dumps(dumped)
    for secret_pii in ("9876543210", "scam@okaxis", "evil.xyz", "Aadhaar"):
        assert secret_pii not in serialized

    share = build_redacted_family_share("sextortion")
    assert share["whatsapp_share_url"].startswith("https://wa.me/?text=")
    for secret_pii in ("9876543210", "scam@okaxis", "evil.xyz", "intimate"):
        assert secret_pii not in share["redacted_text"]


def test_guardian_token_roundtrip_is_stateless_and_tamper_evident():
    token = create_guardian_token("https://example.com/guardian-hook", "Son (Rahul)")
    decoded = decode_guardian_token(token)
    assert decoded["url"] == "https://example.com/guardian-hook"
    assert decoded["label"] == "Son (Rahul)"

    with pytest.raises(ValueError, match="signature"):
        decode_guardian_token(token[:-4] + "0000")


def test_whatsapp_webhook_get_verification_and_hmac_signature_check():
    ok = client.get(
        "/webhook/whatsapp",
        params={"hub.mode": "subscribe", "hub.verify_token": "kavach_verify_token", "hub.challenge": "998877"},
    )
    assert ok.status_code == 200
    assert ok.text == "998877"

    bad = client.get(
        "/webhook/whatsapp",
        params={"hub.mode": "subscribe", "hub.verify_token": "wrong_token", "hub.challenge": "998877"},
    )
    assert bad.status_code == 403

    body = b'{"entry":[]}'
    secret = "my_test_app_secret"
    valid_sig = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    assert verify_whatsapp_signature(body, valid_sig, secret) is True
    assert verify_whatsapp_signature(body, "sha256=deadbeef", secret) is False


def test_whatsapp_wamid_deduplication_cache():
    assert is_duplicate_wamid("wamid.TEST_UNIQUE_1", now=1000.0) is False
    assert is_duplicate_wamid("wamid.TEST_UNIQUE_1", now=1050.0) is True
    assert is_duplicate_wamid("wamid.TEST_UNIQUE_1", now=1350.0) is False
