"""API tests for Phase 3: FastAPI endpoints, SSE streaming, privacy headers, and fallback mode."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_endpoint_and_privacy_headers():
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    assert res.headers["x-kavach-privacy"] == "in-memory-zero-storage"
    assert "no-store" in res.headers["cache-control"]
    body = res.json()
    assert body["status"] == "ok"
    assert body["rbi_patterns_loaded"] >= 12


def test_patterns_endpoint():
    res = client.get("/api/v1/patterns")
    assert res.status_code == 200
    patterns = res.json()
    assert len(patterns) >= 12
    assert any(p["id"] == "IND-ELEC-DISCONNECT" for p in patterns)


def test_analyze_electricity_scam_telugu_output():
    res = client.post(
        "/api/v1/analyze",
        data={
            "text": "Dear customer, your electricity will be disconnected tonight at 9:30 PM. Call officer 9876543210 immediately.",
            "response_language": "te",
            "already_paid": "false",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["verdict"] == "SCAM"
    assert body["response_language"] == "te"
    assert "9876543210" in body["ncrp_draft"]["suspect_phone_numbers"]
    assert body["proactive_response"]["should_reply_to_sender"] is False


def test_analyze_hindi_kyc_scam():
    res = client.post(
        "/api/v1/analyze",
        data={
            "text": "आपका SBI खाता आज रात ब्लॉक हो जाएगा। तुरंत KYC अपडेट करें: http://sbi-kyc-update.xyz/verify",
            "response_language": "hi",
            "already_paid": "true",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["verdict"] == "SCAM"
    assert "GOLDEN HOUR ALERT" in body["ncrp_draft"]["urgency_banner"]


def test_analyze_genuine_message_is_safe():
    res = client.post(
        "/api/v1/analyze",
        data={
            "text": "Your HDFC Bank OTP is 654321 for Rs 299 at BigBasket. Do NOT share this OTP with anyone.",
            "response_language": "en",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["verdict"] == "SAFE"


def test_analyze_sse_stream_emits_steps_and_result():
    res = client.post(
        "/api/v1/analyze/stream",
        data={
            "text": "CBI officer: Digital arrest warrant issued for your FedEx parcel. Call 9123456789 immediately.",
            "response_language": "en",
        },
    )
    assert res.status_code == 200
    assert "text/event-stream" in res.headers["content-type"]
    text = res.text
    assert "event: step" in text
    assert "event: result" in text
    assert '"verdict": "SCAM"' in text


def test_empty_input_rejected():
    res = client.post("/api/v1/analyze", data={"text": "   "})
    assert res.status_code == 400
