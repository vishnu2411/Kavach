"""Zero-Trust Official Alternative Cards — verified safe channels by scam sector (zero third-party links)."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class OfficialAlternativeCard(BaseModel):
    """Verified safe verification guidance rendered directly below SCAM/SUSPICIOUS verdicts."""

    model_config = ConfigDict(extra="forbid")

    sector: str = Field(max_length=64)
    title: str = Field(max_length=140)
    safe_method: str = Field(max_length=400)
    official_portal: str = Field(default="", max_length=120)
    helpline: str = Field(default="1930", max_length=64)


_CARDS: dict[str, OfficialAlternativeCard] = {
    "electricity_disconnection": OfficialAlternativeCard(
        sector="Electricity / Utility",
        title="How to safely check your electricity bill",
        safe_method=(
            "Check your bill directly inside your official state DISCOM app, Bharat BillPay (BBPS), "
            "or the Electricity Bill section of GPay/PhonePe/Paytm — never call a 10-digit personal mobile number."
        ),
        official_portal="bharatbillpay.com",
        helpline="1912 (National Power Helpline) / 1930",
    ),
    "kyc_account_block": OfficialAlternativeCard(
        sector="Banking & KYC",
        title="How to safely verify your bank KYC or account",
        safe_method=(
            "Open your official bank mobile app directly (never via an SMS link), visit your home branch, "
            "or dial the toll-free number printed on the back of your debit/credit card."
        ),
        official_portal="rbi.org.in",
        helpline="Official number on back of your bank card / 1930",
    ),
    "courier_illegal_parcel": OfficialAlternativeCard(
        sector="Courier & Customs",
        title="How to safely track parcels & customs notices",
        safe_method=(
            "Track parcels only on indiapost.gov.in or the official courier app. "
            "Indian Customs and Police never demand penalty payments on WhatsApp or phone calls."
        ),
        official_portal="indiapost.gov.in",
        helpline="1930 / cybercrime.gov.in",
    ),
    "digital_arrest": OfficialAlternativeCard(
        sector="Police / Law Enforcement",
        title="Indian law has NO 'Digital Arrest'",
        safe_method=(
            "Indian Police, CBI, ED, NCB, and courts NEVER conduct online video interrogations or 'digital arrest', "
            "and never ask you to transfer money to a 'safe/escrow' account. Hang up and verify at your local police station."
        ),
        official_portal="cybercrime.gov.in",
        helpline="1930 / 112 (Emergency)",
    ),
    "upi_collect_refund": OfficialAlternativeCard(
        sector="UPI & Digital Payments",
        title="How genuine UPI credits & refunds work",
        safe_method=(
            "Genuine refunds and buyer payments credit automatically to your bank account — you NEVER enter your UPI PIN, "
            "approve a Collect Request, or scan a QR code to receive money. Check your balance directly inside your bank app."
        ),
        official_portal="npci.org.in",
        helpline="1930 / Your Bank App Dispute Section",
    ),
    "traffic_challan": OfficialAlternativeCard(
        sector="Traffic & RTO",
        title="How to safely check RTO e-Challans",
        safe_method=(
            "Never install .apk files sent on WhatsApp. Check and pay genuine traffic challans only on the official "
            "Ministry of Road Transport portal (echallan.parivahan.gov.in) or mParivahan app."
        ),
        official_portal="echallan.parivahan.gov.in",
        helpline="1930",
    ),
    "tax_refund": OfficialAlternativeCard(
        sector="Income Tax",
        title="How to safely check Income Tax refunds",
        safe_method=(
            "Income Tax refunds are credited directly to your pre-validated bank account. "
            "Check refund status only by logging directly into incometax.gov.in."
        ),
        official_portal="incometax.gov.in",
        helpline="1800-103-0025 / 1930",
    ),
    "govt_scheme": OfficialAlternativeCard(
        sector="Government Schemes",
        title="How to safely verify government welfare schemes",
        safe_method=(
            "Government welfare schemes (like PM-Kisan) never charge processing fees or use WhatsApp APK files. "
            "Verify eligibility only on official .gov.in portals or your nearest CSC center."
        ),
        official_portal="pmkisan.gov.in",
        helpline="1930",
    ),
    "loan_app": OfficialAlternativeCard(
        sector="Loans & NBFCs",
        title="How to safely verify a lender",
        safe_method=(
            "Borrow only from RBI-registered banks and NBFCs listed on rbi.org.in. "
            "Never pay upfront processing fees to a personal UPI ID or install loan .apk files."
        ),
        official_portal="rbi.org.in",
        helpline="1930 / cms.rbi.org.in",
    ),
    "investment_group": OfficialAlternativeCard(
        sector="Investments & Trading",
        title="How to safely verify brokers & IPOs",
        safe_method=(
            "Verify every stockbroker and advisor on sebi.gov.in before investing. "
            "Apply for IPOs only through your verified demat app/ASBA — never via WhatsApp/Telegram groups."
        ),
        official_portal="sebi.gov.in",
        helpline="1930 / scores.sebi.gov.in",
    ),
    "sim_swap_esim": OfficialAlternativeCard(
        sector="Telecom & SIM",
        title="How to safely manage SIM or eSIM requests",
        safe_method=(
            "Never forward SMS messages or 20-digit SIM serial numbers to strangers. "
            "Manage SIM/eSIM upgrades only inside your official Airtel/Jio/Vi/BSNL app or store, and report fraud on sancharsaathi.gov.in."
        ),
        official_portal="sancharsaathi.gov.in",
        helpline="1930",
    ),
    "fastag_kyc": OfficialAlternativeCard(
        sector="FASTag & Highways",
        title="How to safely check FASTag KYC",
        safe_method=(
            "Check FASTag status and complete KYC only inside your issuing bank's official app or ihmcl.co.in."
        ),
        official_portal="ihmcl.co.in",
        helpline="1033 (NHAI) / 1930",
    ),
}

_PATTERN_ALIAS: dict[str, str] = {
    "phishing_link": "kyc_account_block",
    "otp_request": "kyc_account_block",
    "fake_customer_care": "kyc_account_block",
    "credit_card_points": "kyc_account_block",
    "army_olx": "upi_collect_refund",
    "wrong_upi_transfer": "upi_collect_refund",
    "sextortion": "digital_arrest",
    "task_job": "investment_group",
    "unknown_contact": "investment_group",
}

_DEFAULT_SAFE_CARD = OfficialAlternativeCard(
    sector="General Financial Safety (RBI BE(A)WARE)",
    title="How to verify any unexpected financial message safely",
    safe_method=(
        "Never click links or call 10-digit mobile numbers from suspicious messages. "
        "Open the official app directly, dial the helpline on the back of your bank card, and report suspected fraud on cybercrime.gov.in or 1930."
    ),
    official_portal="cybercrime.gov.in",
    helpline="1930",
)


def get_official_alternative(
    pattern_id: str | None = None,
    candidate_tags: list[str] | None = None,
) -> OfficialAlternativeCard:
    """Return the verified Official Alternative Card matching `pattern_id` or Step 2 tags."""
    key = (pattern_id or "").strip().lower()
    if key in _CARDS:
        return _CARDS[key]
    if key in _PATTERN_ALIAS:
        return _CARDS[_PATTERN_ALIAS[key]]

    tags = {t.lower() for t in (candidate_tags or [])}
    if tags.intersection({"electricity", "utility_threat"}):
        return _CARDS["electricity_disconnection"]
    if tags.intersection({"digital_arrest", "police_threat", "sextortion"}):
        return _CARDS["digital_arrest"]
    if "customs_parcel" in tags:
        return _CARDS["courier_illegal_parcel"]
    if tags.intersection({"upi_collect", "qr_scam", "pin_to_receive", "marketplace"}):
        return _CARDS["upi_collect_refund"]
    if "sim_swap" in tags:
        return _CARDS["sim_swap_esim"]
    if tags.intersection({"fake_loan", "nbfc"}):
        return _CARDS["loan_app"]
    if tags.intersection({"investment", "ponzi", "job_scam", "telegram_task"}):
        return _CARDS["investment_group"]
    if tags.intersection({"phishing", "kyc", "bank", "otp_request", "vishing", "screen_share"}):
        return _CARDS["kyc_account_block"]

    return _DEFAULT_SAFE_CARD
