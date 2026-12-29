"""4 focused offline unit tests for Bharat UX Phase 1: Official Alternatives & TTSProvider (0 API credits)."""

from fastapi.testclient import TestClient

from app.core.official_alternatives import get_official_alternative
from app.main import app
from app.services.tts_service import MAX_TTS_CHARS, format_speech_text

client = TestClient(app)


def test_speech_formatter_caps_600_chars_and_formats_1930():
    en = format_speech_text("Call **1930** now! Visit https://evil.xyz/phish immediately.", language="en")
    assert "one nine three zero" in en
    assert "evil.xyz" not in en

    te = format_speech_text("వెంటనే 1930 కు కాల్ చేయండి.", language="te")
    assert "1 9 3 0" in te

    long_text = format_speech_text("A" * 1000, language="en")
    assert len(long_text) <= MAX_TTS_CHARS


def test_official_alternative_card_mapped_for_core_sectors():
    elec = get_official_alternative("electricity_disconnection")
    assert "DISCOM" in elec.safe_method and "BBPS" in elec.safe_method

    bank = get_official_alternative("kyc_account_block")
    assert "rbi.org.in" in bank.official_portal

    police = get_official_alternative("digital_arrest")
    assert "NO 'Digital Arrest'" in police.title


def test_analyze_returns_official_alternative_and_accepts_preferred_output_language():
    res = client.post(
        "/api/v1/analyze",
        data={
            "text": "Dear customer, your electricity will be disconnected tonight at 9:30 PM. Call officer 98XXXXXX21 immediately.",
            "preferred_output_language": "te",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["verdict"] == "SCAM"
    assert body["response_language"] == "te"
    assert body["official_alternative"] is not None
    assert body["official_alternative"]["sector"] == "Electricity / Utility"


def test_tts_endpoint_rejects_overlong_text_with_422():
    res = client.post("/api/v1/tts", json={"text": "x" * (MAX_TTS_CHARS + 5), "language": "te"})
    assert res.status_code == 422
    assert "no-store" in res.headers["cache-control"]
