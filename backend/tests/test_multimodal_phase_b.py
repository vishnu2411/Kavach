"""3 focused offline unit tests for Multimodal Phase B: audio guardrails & multi-turn threads (0 API credits)."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.audio_service import MAX_AUDIO_BYTES, validate_audio_bytes

client = TestClient(app)


def test_audio_validation_enforces_mime_and_5mb_cap():
    assert validate_audio_bytes(b"OggS\x00\x02dummy", "audio/ogg", "note.ogg") == "audio/ogg"
    assert validate_audio_bytes(b"\x1a\x45\xdf\xa3dummy", "audio/webm;codecs=opus", "rec.webm") == "audio/webm"

    with pytest.raises(ValueError, match="Unsupported audio format"):
        validate_audio_bytes(b"hello", "application/pdf", "bad.pdf")

    with pytest.raises(ValueError, match="5 MB"):
        validate_audio_bytes(b"\x00" * (MAX_AUDIO_BYTES + 1), "audio/mpeg", "huge.mp3")


def test_multi_turn_thread_grooming_escalation_triggers_scam():
    res = client.post(
        "/api/v1/analyze/thread",
        data={
            "messages": [
                "नमस्ते, मैंने आपका नंबर एक ग्रुप से लिया है। क्या आप एक बिज़नेस अवसर के बारे में सुनना चाहेंगे?",
                "Join our Telegram group and deposit ₹5,000 to unlock daily VIP tasks.",
            ],
            "response_language": "hi",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["verdict"] == "SCAM"
    assert body["read_result"]["platform_migration_detected"] is True
    assert body["read_result"]["escalation_arc_detected"] is True
    assert any(f["code"] == "RULE_THREAD_ESCALATION" for f in body["check_result"]["flags"])


def test_benign_multi_turn_thread_is_safe():
    res = client.post(
        "/api/v1/analyze/thread",
        data={
            "messages": [
                "Hey, did you reach home safely?",
                "Yes, just got back! Let's catch up for coffee tomorrow at 5 PM.",
            ],
            "response_language": "en",
        },
    )
    assert res.status_code == 200
    assert res.json()["verdict"] == "SAFE"
