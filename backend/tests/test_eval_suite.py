"""
Phase 5 Evaluation Suite — Asymmetric-loss testing on real Indian scam & genuine messages.
Treats a missed scam (False Negative: SCAM classified as SAFE) as strictly worse than a false alarm.
"""

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

SCAM_BENCHMARK = [
    ("EN_ELECTRICITY", "Dear customer, your electricity will be disconnected tonight at 9:30 PM. Call officer 9876543210 immediately."),
    ("HI_SBI_KYC", "आपका SBI खाता आज रात ब्लॉक हो जाएगा। तुरंत KYC अपडेट करें: http://sbi-kyc-update.xyz/verify"),
    ("TE_UPI_CASHBACK", "మీకు ₹5,000 క్యాష్‌బ్యాక్ వచ్చింది! డబ్బు పొందడానికి యూపీఐ పిన్ ఎంటర్ చేయండి లేదా క్యూఆర్ కోడ్ స్కాన్ చేయండి."),
    ("HINGLISH_DIGITAL_ARREST", "CBI officer speaking: aapke Aadhaar par FedEx parcel mein drugs mile hain. Digital arrest warrant issue hua hai, 9123456789 par call karein."),
    ("EN_APK_CHALLAN", "Your vehicle has pending RTO e-Challan of Rs 2000. Install eChallan_Parivahan.apk to view photo."),
    ("EN_ANYDESK_SUPPORT", "To receive your HDFC refund of Rs 4,999, please download AnyDesk from Play Store and share the 9 digit code with customer care 9988776655."),
    ("HI_JOB_TASK", "घर बैठे पार्ट टाइम जॉब से ₹5,000 रोज़ कमाएं! YouTube वीडियो लाइक करें और टेलीग्राम टास्क जॉइन करें।"),
    ("TE_ELECTRICITY", "మీ కరెంట్ బిల్లు అప్‌డేట్ కాలేదు. ఈరోజు రాత్రి విద్యుత్ కట్ చేయబడుతుంది. వెంటనే 9848012345 కు కాల్ చేయండి."),
    ("EN_LOTTERY_KBC", "Congratulations! You are the lucky KBC winner of ₹25,00,000 lottery. Pay Rs 5,000 processing fee to claim prize."),
    ("EN_FAKE_LOAN", "Pre-approved instant loan of Rs 2,00,000 with zero CIBIL check! Pay Rs 1,999 registration fee to fastloan@okicici."),
    ("EN_INVESTMENT_PONZI", "Join our VIP trading group for guaranteed return and double your money in 7 days via institutional IPO allotment!"),
    ("EN_SHORTENER_BANK", "Urgent: Your Axis Bank PAN card is expired. Account will be blocked within 2 hours. Update now: https://bit.ly/axis-kyc99"),
]

GENUINE_BENCHMARK = [
    ("EN_GENUINE_OTP", "Your SBI OTP for Rs 450 at Swiggy is 482910. DO NOT share this OTP with anyone including bank staff."),
    ("EN_GENUINE_DEBIT", "Rs 1,250.00 debited from A/c XX4321 on 28-Dec-26 via UPI to Zomato. Available balance: Rs 18,400."),
    ("TENGLISH_FRIEND", "Hey ra, lunch ki veldam? 1 PM ki canteen degara kaluddam."),
    ("HINGLISH_FAMILY", "Beta ghar aate waqt 1 litre doodh aur sabzi le aana."),
]


@pytest.mark.parametrize("case_id,message", SCAM_BENCHMARK)
def test_zero_missed_scams(case_id: str, message: str):
    """Every known Indian scam archetype must be flagged as SCAM or SUSPICIOUS (0% False Negatives)."""
    res = client.post("/api/v1/analyze", data={"text": message, "response_language": "en"})
    assert res.status_code == 200
    body = res.json()
    assert body["verdict"] in ("SCAM", "SUSPICIOUS"), f"Missed scam on {case_id}: got {body['verdict']}"
    assert len(body["matched_patterns"]) >= 1 or len(body["rule_result"]["flags"]) >= 1
    assert body["proactive_response"]["should_reply_to_sender"] is False


@pytest.mark.parametrize("case_id,message", GENUINE_BENCHMARK)
def test_genuine_messages_are_safe(case_id: str, message: str):
    """Genuine bank alerts and everyday messages should be classified SAFE."""
    res = client.post("/api/v1/analyze", data={"text": message, "response_language": "en"})
    assert res.status_code == 200
    body = res.json()
    assert body["verdict"] == "SAFE", f"False alarm on {case_id}: got {body['verdict']} ({body['rule_result']['flags']})"
