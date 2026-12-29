"""3 focused offline unit tests for Incident Kit Phase 1: 1930/RBI 5-day vs Chakshu/TAFCOP (0 API credits)."""

from fastapi.testclient import TestClient

from app.main import app
from app.schemas.pipeline import IncidentLossStatus
from app.services.check_rules import run_check_rules
from app.services.incident_kit import build_incident_kit
from app.services.read_service import _deterministic_extract_signals

client = TestClient(app)


def test_attempt_only_digital_arrest_routes_to_chakshu_and_tafcop():
    read_res = _deterministic_extract_signals(
        "TRAI / CBI Cyber Cell: Fake SIM issued on your Aadhaar. Digital arrest warrant active. Call 98XXXXXX21."
    )
    check_res = run_check_rules(read_res)
    kit = build_incident_kit(
        read_res=read_res,
        check_res=check_res,
        matched_pattern_id="digital_arrest",
        loss_status=IncidentLossStatus.ATTEMPT_ONLY,
    )
    assert kit.primary_route == "CHAKSHU_SAATHI"
    assert kit.chakshu.show_tafcop is True
    assert "98XXXXXX21" in kit.chakshu.suspect_numbers
    assert "sancharsaathi.gov.in" in kit.chakshu.portal_url


def test_money_lost_sbi_anydesk_routes_to_golden_hour_with_rbi_5_day_and_sbi_freeze():
    read_res = _deterministic_extract_signals(
        "SBI customer care: Install AnyDesk to unblock your YONO account and receive refund of Rs 15,000.",
        already_paid=True,
    )
    check_res = run_check_rules(read_res)
    kit = build_incident_kit(
        read_res=read_res,
        check_res=check_res,
        matched_pattern_id="fake_customer_care",
        loss_status=IncidentLossStatus.MONEY_LOST_OR_OTP_SHARED,
    )
    assert kit.primary_route == "GOLDEN_HOUR_1930"
    assert "5 calendar days" in " ".join(kit.golden_hour.rbi_5_day_checklist)
    assert "85% compensation" in " ".join(kit.golden_hour.rbi_5_day_checklist)
    assert any("SBI" in b.bank_name for b in kit.golden_hour.bank_contacts)
    assert any("Airplane Mode" in s for s in kit.golden_hour.containment_steps)


def test_incident_kit_endpoint_switches_routing_dynamically():
    read_res = _deterministic_extract_signals(
        "Dear customer, your electricity will be disconnected tonight at 9:30 PM. Call officer 98XXXXXX21."
    )
    res_no = client.post(
        "/api/v1/incident-kit",
        json={
            "read_result": read_res.model_dump(),
            "matched_pattern_id": "electricity_disconnection",
            "loss_status": "ATTEMPT_ONLY",
        },
    )
    assert res_no.status_code == 200
    assert res_no.json()["primary_route"] == "CHAKSHU_SAATHI"

    res_yes = client.post(
        "/api/v1/incident-kit",
        json={
            "read_result": read_res.model_dump(),
            "matched_pattern_id": "electricity_disconnection",
            "loss_status": "MONEY_LOST_OR_OTP_SHARED",
        },
    )
    assert res_yes.status_code == 200
    assert res_yes.json()["primary_route"] == "GOLDEN_HOUR_1930"
