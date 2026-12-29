"""2 focused offline WebSocket tests for Multimodal Phase C: Speakerphone Guard (0 API credits)."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_live_call_ws_emits_hang_up_alert_on_digital_arrest_chunk():
    with client.websocket_connect("/ws/live-call") as ws:
        ws.send_json({"transcript": "CBI Cyber Cell se bol raha hoon, call mat kaatna, digital arrest warrant hai."})
        packet = ws.receive_json()
        assert packet["alert_level"] == "CRITICAL"
        assert packet["matched_pattern_id"] == "digital_arrest"
        assert "HANG UP NOW" in packet["banner_text"]


def test_live_call_ws_stays_clear_on_normal_call():
    with client.websocket_connect("/ws/live-call") as ws:
        ws.send_json({"transcript": "Hello, I am reaching home in 15 minutes, please keep dinner ready."})
        packet = ws.receive_json()
        assert packet["alert_level"] == "CLEAR"
        assert packet["matched_pattern_id"] == "safe_legitimate"
