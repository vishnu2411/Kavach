"""Verified directory of major Indian bank/wallet fraud helplines & NCRP category mappings."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BankHelplineEntry:
    bank_name: str
    aliases: tuple[str, ...]
    toll_free: str
    freeze_steps: str
    official_portal: str


BANK_HELPLINES: list[BankHelplineEntry] = [
    BankHelplineEntry(
        bank_name="State Bank of India (SBI)",
        aliases=("sbi", "state bank", "yono"),
        toll_free="1800-1234 / 1800-2100",
        freeze_steps="Block ATM/Debit card via YONO SBI app or SMS 'BLOCK <last 4 digits>' to 567676; disable UPI immediately.",
        official_portal="sbi.co.in",
    ),
    BankHelplineEntry(
        bank_name="HDFC Bank",
        aliases=("hdfc",),
        toll_free="1800-1600 / 1800-2600",
        freeze_steps="Hotlist card inside HDFC MobileBanking / NetBanking under Cards -> Block; report unauthorized UPI immediately.",
        official_portal="hdfcbank.com",
    ),
    BankHelplineEntry(
        bank_name="ICICI Bank",
        aliases=("icici", "imobile"),
        toll_free="1800-1080",
        freeze_steps="Open iMobile Pay -> Cards -> Block Card immediately and lock internet banking/UPI.",
        official_portal="icicibank.com",
    ),
    BankHelplineEntry(
        bank_name="Axis Bank",
        aliases=("axis",),
        toll_free="1800-103-5577",
        freeze_steps="Block card via Axis Mobile app -> Services -> Block & Replace; report fraud via 24x7 helpline.",
        official_portal="axisbank.com",
    ),
    BankHelplineEntry(
        bank_name="Kotak Mahindra Bank",
        aliases=("kotak",),
        toll_free="1860-266-2666",
        freeze_steps="Lock debit/credit card via Kotak811/Mobile Banking app immediately and raise dispute.",
        official_portal="kotak.com",
    ),
    BankHelplineEntry(
        bank_name="Canara Bank",
        aliases=("canara",),
        toll_free="1800-1030",
        freeze_steps="Block card via Canara ai1 app or call 1800-1030 immediately to freeze account/UPI.",
        official_portal="canarabank.com",
    ),
    BankHelplineEntry(
        bank_name="Punjab National Bank (PNB)",
        aliases=("pnb", "punjab national"),
        toll_free="1800-1800 / 1800-2021",
        freeze_steps="Hotlist card via PNB ONE app or SMS 'HOT <16-digit card>' to 5607040.",
        official_portal="pnbindia.in",
    ),
    BankHelplineEntry(
        bank_name="Bank of Baroda (BoB)",
        aliases=("bob", "bank of baroda"),
        toll_free="1800-5700",
        freeze_steps="Block card inside bob World app -> Cards -> Manage Debit Cards immediately.",
        official_portal="bankofbaroda.in",
    ),
    BankHelplineEntry(
        bank_name="IndusInd Bank",
        aliases=("indusind", "induslnd"),
        toll_free="1860-267-7777",
        freeze_steps="Freeze card via INDIE / IndusMobile app and report unauthorized debit immediately.",
        official_portal="indusind.com",
    ),
    BankHelplineEntry(
        bank_name="Paytm Payments / UPI",
        aliases=("paytm",),
        toll_free="0120-4456-456",
        freeze_steps="Open Paytm -> 24x7 Help -> Report Fraud & Unauthorized Transaction; also alert your linked bank.",
        official_portal="paytm.com",
    ),
    BankHelplineEntry(
        bank_name="PhonePe UPI",
        aliases=("phonepe",),
        toll_free="080-68727374 / 022-68727374",
        freeze_steps="Open PhonePe -> Help -> Report Fraud on the transaction and notify your linked bank immediately.",
        official_portal="phonepe.com",
    ),
    BankHelplineEntry(
        bank_name="Google Pay (GPay)",
        aliases=("gpay", "google pay"),
        toll_free="1800-419-0157",
        freeze_steps="Open Google Pay -> Transaction -> Raise Dispute -> Report Fraud, and call your linked bank immediately.",
        official_portal="pay.google.com",
    ),
]

NCRP_CATEGORY_MAP: dict[str, tuple[str, str]] = {
    "upi_collect_refund": ("Online Financial Fraud", "UPI Related Frauds"),
    "wrong_upi_transfer": ("Online Financial Fraud", "UPI Related Frauds"),
    "army_olx": ("Online Financial Fraud", "UPI / Online Marketplace Fraud"),
    "digital_arrest": ("Online Financial Fraud", "Online Cyber Trafficking / Impersonation of Law Enforcement"),
    "courier_illegal_parcel": ("Online Financial Fraud", "Impersonation / Courier & Customs Fraud"),
    "sextortion": ("Other Cyber Crime", "Cyber Blackmailing / Sextortion"),
    "kyc_account_block": ("Online Financial Fraud", "Internet Banking / Phishing Related Fraud"),
    "phishing_link": ("Online Financial Fraud", "Internet Banking / Phishing Related Fraud"),
    "credit_card_points": ("Online Financial Fraud", "Debit/Credit Card Fraud / Phishing"),
    "otp_request": ("Online Financial Fraud", "OTP / Vishing Related Fraud"),
    "electricity_disconnection": ("Online Financial Fraud", "Utility Bill Impersonation / Vishing Fraud"),
    "fake_customer_care": ("Online Financial Fraud", "Fake Customer Care / Remote Access Fraud"),
    "sim_swap_esim": ("Online Financial Fraud", "SIM Swap Fraud"),
    "traffic_challan": ("Online Financial Fraud", "Malicious APK / e-Challan Phishing"),
    "tax_refund": ("Online Financial Fraud", "Income Tax Refund Phishing"),
    "govt_scheme": ("Online Financial Fraud", "Government Scheme Impersonation Fraud"),
    "fastag_kyc": ("Online Financial Fraud", "FASTag / Phishing Fraud"),
    "loan_app": ("Online Financial Fraud", "Fake Loan App / NBFC Fraud"),
    "task_job": ("Online Financial Fraud", "Online Job / Prepaid Task Fraud"),
    "investment_group": ("Online Financial Fraud", "Investment / Trading / Crypto Fraud"),
    "lottery_prize": ("Online Financial Fraud", "Lottery / Prize Advance-Fee Fraud"),
    "advance_fee": ("Online Financial Fraud", "Advance Fee / Wire Fraud"),
    "romance_scam": ("Other Cyber Crime", "Online Matrimonial / Romance Impersonation Fraud"),
    "family_emergency": ("Online Financial Fraud", "Impersonation / Emergency Wire Fraud"),
    "unknown_contact": ("Online Financial Fraud", "Unsolicited Financial Lure"),
}


def detect_mentioned_banks(entities: list[str], raw_text: str) -> list[BankHelplineEntry]:
    """Return verified bank/wallet helpline entries matching extracted entities or message text."""
    haystack = f"{' '.join(entities)} {raw_text}".lower()
    matched: list[BankHelplineEntry] = []
    for entry in BANK_HELPLINES:
        if any(alias in haystack for alias in entry.aliases):
            matched.append(entry)
    return matched[:3]


def get_ncrp_mapping(pattern_id: str) -> tuple[str, str]:
    key = (pattern_id or "").strip().lower()
    return NCRP_CATEGORY_MAP.get(key, ("Online Financial Fraud", "Suspicious Communication / Cyber Fraud"))
