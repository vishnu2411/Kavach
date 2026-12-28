"""Unit tests for Phase 2: RBI BE(A)WARE scam library, rule engine, and NCRP 1930 builder."""

from app.models.schemas import ExtractedMessage, MatchedPattern
from app.services.ncrp_builder import build_ncrp_1930_draft
from app.services.pattern_library import load_scam_patterns, search_patterns
from app.services.rule_engine import run_rule_engine


def test_rbi_pattern_library_loads():
    patterns = load_scam_patterns()
    assert len(patterns) >= 12
    ids = {p.id for p in patterns}
    assert "RBI-A01-PHISHING" in ids
    assert "RBI-A03-UPI-COLLECT" in ids
    assert "IND-ELEC-DISCONNECT" in ids
    assert "IND-DIGITAL-ARREST" in ids


def test_electricity_scam_english_is_scam_floor():
    msg = ExtractedMessage(
        raw_text="Dear customer, your electricity will be disconnected tonight at 9:30 PM. Call officer 9876543210 immediately.",
        detected_language="en",
        phone_numbers=["9876543210"],
        claimed_entity="Electricity Department",
    )
    res = run_rule_engine(msg)
    assert res.minimum_verdict_floor == "SCAM"
    codes = {f.code for f in res.flags}
    assert "ELECTRICITY_DISCONNECT_THREAT" in codes
    assert "PERSONAL_MOBILE_FOR_OFFICIAL_ENTITY" in codes

    matches = search_patterns(tags=res.candidate_pattern_tags, query_text=msg.raw_text)
    assert any(m.id == "IND-ELEC-DISCONNECT" for m in matches)


def test_hindi_kyc_phishing_lookalike_domain():
    msg = ExtractedMessage(
        raw_text="आपका SBI खाता आज रात ब्लॉक हो जाएगा। तुरंत KYC अपडेट करें: http://sbi-kyc-update.xyz/verify",
        detected_language="hi",
        urls=["http://sbi-kyc-update.xyz/verify"],
        claimed_entity="SBI",
    )
    res = run_rule_engine(msg)
    assert res.minimum_verdict_floor == "SCAM"
    assert "sbi-kyc-update.xyz" in res.suspicious_domains
    assert any(f.code == "LOOKALIKE_DOMAIN" for f in res.flags)


def test_telugu_upi_pin_receive_trap():
    msg = ExtractedMessage(
        raw_text="మీకు ₹5,000 క్యాష్‌బ్యాక్ వచ్చింది! డబ్బు పొందడానికి యూపీఐ పిన్ ఎంటర్ చేయండి లేదా క్యూఆర్ కోడ్ స్కాన్ చేయండి.",
        english_summary="You received Rs 5,000 cashback! Enter UPI PIN or scan QR code to receive money.",
        detected_language="te",
        amounts=["₹5,000"],
        asks_for_payment_or_pin=True,
    )
    res = run_rule_engine(msg)
    assert res.minimum_verdict_floor == "SCAM"
    assert any(f.code == "UPI_PIN_OR_QR_TO_RECEIVE" for f in res.flags)


def test_digital_arrest_hinglish():
    msg = ExtractedMessage(
        raw_text="CBI officer speaking: aapke naam par FedEx parcel mein drugs mile hain. Digital arrest warrant issue hua hai, turant video call par aaiye.",
        detected_language="Hinglish",
        claimed_entity="CBI",
    )
    res = run_rule_engine(msg)
    assert res.minimum_verdict_floor == "SCAM"
    assert any(f.code == "DIGITAL_ARREST_OR_POLICE_THREAT" for f in res.flags)


def test_apk_echallan_scam():
    msg = ExtractedMessage(
        raw_text="Your vehicle has pending RTO e-Challan of Rs 2000. Download eChallan_Parivahan.apk to view photo.",
        detected_language="en",
    )
    res = run_rule_engine(msg)
    assert res.minimum_verdict_floor in ("SUSPICIOUS", "SCAM")
    assert any(f.code == "APK_DOWNLOAD_LINK" for f in res.flags)


def test_genuine_bank_otp_alert_is_safe():
    msg = ExtractedMessage(
        raw_text="Your SBI OTP for Rs 450 at Swiggy is 482910. DO NOT share this OTP with anyone including bank staff.",
        detected_language="en",
        amounts=["Rs 450"],
        claimed_entity="SBI",
    )
    res = run_rule_engine(msg)
    assert res.minimum_verdict_floor == "SAFE"
    assert res.risk_score == 0


def test_genuine_friend_message_is_safe():
    msg = ExtractedMessage(
        raw_text="Hey ra, lunch ki veldam? 1 PM ki canteen degara kaluddam.",
        english_summary="Hey, shall we go for lunch? Let us meet near the canteen at 1 PM.",
        detected_language="Tenglish",
    )
    res = run_rule_engine(msg)
    assert res.minimum_verdict_floor == "SAFE"


def test_ncrp_1930_draft_builder():
    msg = ExtractedMessage(
        raw_text="Call 9876543210 or pay fraud@okaxis immediately.",
        phone_numbers=["9876543210"],
        upi_ids=["fraud@okaxis"],
        amounts=["₹12,000"],
        already_paid=True,
    )
    matched = [
        MatchedPattern(
            pattern_id="IND-ELEC-DISCONNECT",
            pattern_name="Electricity Bill Disconnection Threat Scam",
            rbi_section="RBI BE(A)WARE Part A (2)",
            rbi_precaution="Never call personal mobile numbers for utility bills.",
            why_it_matches="Matches electricity disconnect threat.",
        )
    ]
    draft = build_ncrp_1930_draft(msg, "SCAM", matched)
    assert draft.helpline_number == "1930"
    assert "GOLDEN HOUR ALERT" in draft.urgency_banner
    assert "9876543210" in draft.complaint_narrative
    assert "fraud@okaxis" in draft.complaint_narrative
