"""Canonical Indian Scam & Safe Pattern Library (25+ pattern_ids mapped to RBI BE(A)WARE)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PatternCard:
    pattern_id: str
    title: str
    is_scam: bool
    rbi_section: str
    why_scam: str
    what_to_do: str
    safe_counterpart: str
    ncrp_sub_category: str


PATTERN_LIBRARY: dict[str, PatternCard] = {
    "digital_arrest": PatternCard(
        pattern_id="digital_arrest",
        title="Digital Arrest / Fake Police, CBI or Cyber Cell Coercion",
        is_scam=True,
        rbi_section="RBI BE(A)WARE Part A (2 & 14) — Impersonation & Money Mules",
        why_scam="Indian police, CBI, ED, courts, and TRAI NEVER conduct 'digital arrest' over phone/video calls or demand transfers to 'safe/escrow' accounts.",
        what_to_do="Disconnect immediately, tell a family member, transfer zero money, and call 1930.",
        safe_counterpart="Official police summons are served in writing/person by your local police station.",
        ncrp_sub_category="Digital Arrest / Impersonation of Law Enforcement",
    ),
    "electricity_disconnection": PatternCard(
        pattern_id="electricity_disconnection",
        title="Electricity Bill Disconnection Threat Scam",
        is_scam=True,
        rbi_section="RBI BE(A)WARE Part A (2 & 6) — Vishing & Remote Access Impersonation",
        why_scam="Power distribution companies (DISCOMs) never threaten same-night disconnection via a personal 10-digit mobile number.",
        what_to_do="Do not call the mobile number. Verify your bill directly on your official DISCOM app or UPI BBPS.",
        safe_counterpart="utility_bill_genuine: Official DISCOM reminders point to official portals/auto-pay without personal mobile callbacks.",
        ncrp_sub_category="Utility Bill / Electricity Impersonation Fraud",
    ),
    "upi_collect_refund": PatternCard(
        pattern_id="upi_collect_refund",
        title="UPI Collect-Request / Cashback / QR Refund Trap",
        is_scam=True,
        rbi_section="RBI BE(A)WARE Part A (3 & 9) — UPI Collect & QR Code Scams",
        why_scam="You NEVER need to enter your UPI PIN, approve a collect request, or scan a QR code to RECEIVE money or refunds.",
        what_to_do="Decline the collect request immediately, do not enter your UPI PIN, and block the sender.",
        safe_counterpart="txn_alert: Genuine credits arrive automatically with zero PIN or QR action required.",
        ncrp_sub_category="UPI Related Frauds",
    ),
    "courier_illegal_parcel": PatternCard(
        pattern_id="courier_illegal_parcel",
        title="Fake Courier / Customs Seized Parcel Scam",
        is_scam=True,
        rbi_section="RBI BE(A)WARE Part A (2) — Vishing & Impersonation",
        why_scam="Fraudsters pose as FedEx/DHL/Customs claiming illegal drugs or unpaid customs tax on a parcel to extort money.",
        what_to_do="Do not pay any customs fee via unknown links or stay on call. Verify tracking only on official courier sites.",
        safe_counterpart="delivery_update: Genuine deliveries link to official domains (flipkart.com, amazon.in, indiapost.gov.in).",
        ncrp_sub_category="Courier / Customs Impersonation Fraud",
    ),
    "kyc_account_block": PatternCard(
        pattern_id="kyc_account_block",
        title="Fake Bank KYC / PAN Expiry Account-Block Phishing",
        is_scam=True,
        rbi_section="RBI BE(A)WARE Part A (1) — Phishing Links",
        why_scam="Banks never threaten instant account blocking via third-party/lookalike SMS links to steal login credentials or OTPs.",
        what_to_do="Do not click the link. Check your KYC status directly inside your official bank app or branch.",
        safe_counterpart="account_service: Genuine bank notices never ask for credentials on non-official domains.",
        ncrp_sub_category="Internet Banking / Phishing Related Fraud",
    ),
    "sextortion": PatternCard(
        pattern_id="sextortion",
        title="Sextortion / Video-Leak Blackmail Scam",
        is_scam=True,
        rbi_section="RBI BE(A)WARE Part C — Cyber Extortion Reporting",
        why_scam="Scammers threaten to share recorded/morphed intimate videos with your contacts unless you pay money or crypto.",
        what_to_do="Do not pay (paying leads to repeat demands). Block immediately, lock social privacy, and report on cybercrime.gov.in.",
        safe_counterpart="None — blackmail threats are always fraudulent.",
        ncrp_sub_category="Cyber Blackmail / Sextortion",
    ),
    "task_job": PatternCard(
        pattern_id="task_job",
        title="Online Part-Time Job / Telegram Prepaid Task Scam",
        is_scam=True,
        rbi_section="RBI BE(A)WARE Part A (13) — Online Job Frauds",
        why_scam="Legitimate employers never ask for upfront registration fees or 'prepaid task' deposits to earn daily wages for liking videos/reviews.",
        what_to_do="Do not transfer any deposit. Exit the WhatsApp/Telegram group and block the recruiter.",
        safe_counterpart="job_update: Genuine interview invites never demand upfront fees.",
        ncrp_sub_category="Online Job / Prepaid Task Fraud",
    ),
    "investment_group": PatternCard(
        pattern_id="investment_group",
        title="Guaranteed-Return Trading / Crypto Bot / Fake IPO Group Scam",
        is_scam=True,
        rbi_section="RBI BE(A)WARE Part B (5) — Money Circulation / Ponzi Schemes",
        why_scam="Any trading bot, WhatsApp group, or VIP IPO scheme promising guaranteed/risk-free high returns is fraudulent.",
        what_to_do="Do not send funds to unknown trading apps or mule accounts. Verify brokers on sebi.gov.in.",
        safe_counterpart="promo_marketing: Regulated mutual funds/brokers always carry market-risk disclaimers.",
        ncrp_sub_category="Investment / Trading / Crypto Fraud",
    ),
    "wrong_upi_transfer": PatternCard(
        pattern_id="wrong_upi_transfer",
        title="Fake 'Wrong UPI Transfer' Send-Back Scam",
        is_scam=True,
        rbi_section="RBI BE(A)WARE Part A (3) — UPI Related Frauds",
        why_scam="Scammers send fake SMS credit alerts or lure you into 'returning' money via a UPI collect trap.",
        what_to_do="Check your actual bank app statement first. Never send money back under urgency; ask them to raise a bank dispute.",
        safe_counterpart="txn_alert: Real credits appear in your official bank passbook/app balance.",
        ncrp_sub_category="UPI Related Frauds",
    ),
    "army_olx": PatternCard(
        pattern_id="army_olx",
        title="OLX / Marketplace Fake Army-Officer Buyer Scam",
        is_scam=True,
        rbi_section="RBI BE(A)WARE Part A (3) — Frauds Using Online Sales Platforms",
        why_scam="Impostors pose as defence personnel buying items online and trick sellers into approving UPI collect requests or scanning QR codes.",
        what_to_do="Never scan a QR code or enter UPI PIN to receive payment from an online buyer.",
        safe_counterpart="Genuine buyers send money directly to your UPI ID without sending you a QR/collect prompt.",
        ncrp_sub_category="Online Marketplace / OLX Fraud",
    ),
    "sim_swap_esim": PatternCard(
        pattern_id="sim_swap_esim",
        title="SIM Swap / Fake eSIM Upgrade Social Engineering",
        is_scam=True,
        rbi_section="RBI BE(A)WARE Part A (7) — SIM Swap / SIM Cloning",
        why_scam="Fraudsters trick you into forwarding a 20-digit SIM serial or eSIM SMS to hijack your mobile number and intercept banking OTPs.",
        what_to_do="Never forward SIM/eSIM messages or share your SIM serial. Contact your telecom operator via their official app.",
        safe_counterpart="Official telecom upgrades happen only when initiated by you.",
        ncrp_sub_category="SIM Swap Fraud",
    ),
    "fastag_kyc": PatternCard(
        pattern_id="fastag_kyc",
        title="Fake FASTag KYC / Blacklist Phishing Scam",
        is_scam=True,
        rbi_section="RBI BE(A)WARE Part A (1) — Phishing Links",
        why_scam="Scammers threaten FASTag blacklisting and send lookalike links or APK files to steal card/UPI credentials.",
        what_to_do="Check FASTag status only on your issuing bank's official app or ihmcl.co.in.",
        safe_counterpart="Official FASTag reminders never use third-party domains or personal mobile numbers.",
        ncrp_sub_category="FASTag / Phishing Fraud",
    ),
    "loan_app": PatternCard(
        pattern_id="loan_app",
        title="Fake Instant Loan App / Predatory NBFC Scam",
        is_scam=True,
        rbi_section="RBI BE(A)WARE Part B (1, 2 & 4) — Fake Loan Ads & Apps",
        why_scam="Rogue loan apps promise zero-CIBIL instant loans via .apk files or demand upfront fees, then extort borrowers.",
        what_to_do="Never install loan .apk files or pay advance fees. Borrow only from RBI-registered lenders on rbi.org.in.",
        safe_counterpart="Genuine bank loan offers appear inside your verified bank app without advance UPI fees.",
        ncrp_sub_category="Fake Loan App / NBFC Fraud",
    ),
    "traffic_challan": PatternCard(
        pattern_id="traffic_challan",
        title="Fake RTO e-Challan APK / Phishing Link Scam",
        is_scam=True,
        rbi_section="RBI BE(A)WARE Part A (1 & 4) — Phishing & Unverified Mobile Apps",
        why_scam="Fraudsters send fake traffic challan notices with .apk files or non-.gov.in links to infect phones and steal OTPs.",
        what_to_do="Never install e-Challan .apk files. Verify challans only on echallan.parivahan.gov.in.",
        safe_counterpart="Official challan portals always end in .gov.in.",
        ncrp_sub_category="Malicious App / e-Challan Phishing",
    ),
    "tax_refund": PatternCard(
        pattern_id="tax_refund",
        title="Fake Income Tax Refund Phishing Scam",
        is_scam=True,
        rbi_section="RBI BE(A)WARE Part A (1) — Phishing Links",
        why_scam="Income Tax refunds are credited directly to your pre-validated bank account; the department never sends non-.gov.in claim links.",
        what_to_do="Do not click the link. Check refund status only on incometax.gov.in.",
        safe_counterpart="Official tax communications point strictly to incometax.gov.in.",
        ncrp_sub_category="Income Tax Refund Phishing",
    ),
    "govt_scheme": PatternCard(
        pattern_id="govt_scheme",
        title="Fake Government Scheme (PM-Kisan / Relief Fund) Scam",
        is_scam=True,
        rbi_section="RBI BE(A)WARE Part A (1 & 4) — Phishing & Malicious Apps",
        why_scam="Government welfare schemes never charge processing fees or distribute benefits via non-.gov.in domains or WhatsApp APKs.",
        what_to_do="Do not pay any fee or install APKs. Verify schemes only on official .gov.in portals.",
        safe_counterpart="Official government portals always end in .gov.in or .nic.in.",
        ncrp_sub_category="Government Scheme Impersonation Fraud",
    ),
    "advance_fee": PatternCard(
        pattern_id="advance_fee",
        title="Advance-Fee / Processing Charge / Emergency Wire Scam",
        is_scam=True,
        rbi_section="RBI BE(A)WARE Part A (12) & Part B (2) — Advance-Fee Frauds",
        why_scam="Scammers demand upfront processing, verification, or emergency wire transfers under false promises or fabricated crises.",
        what_to_do="Never pay upfront fees to receive money, relief funds, or prizes. Verify any family emergency by calling them directly.",
        safe_counterpart="Genuine payouts and relief transfers never require upfront personal payments.",
        ncrp_sub_category="Advance Fee / Wire Fraud",
    ),
    "fake_customer_care": PatternCard(
        pattern_id="fake_customer_care",
        title="Fake Customer Care / Remote-Access (AnyDesk) Support Scam",
        is_scam=True,
        rbi_section="RBI BE(A)WARE Part A (6 & 8) — Screen Sharing & Fake Helplines",
        why_scam="Fake support agents use personal mobile numbers and ask victims to install AnyDesk/TeamViewer to drain bank accounts.",
        what_to_do="Never install screen-sharing apps for support. Use only the helpline printed on your bank card or official app.",
        safe_counterpart="Official bank support never asks for remote screen access or OTPs.",
        ncrp_sub_category="Fake Customer Care / Screen Sharing Fraud",
    ),
    "otp_request": PatternCard(
        pattern_id="otp_request",
        title="OTP / Security-Code Harvesting Scam",
        is_scam=True,
        rbi_section="RBI BE(A)WARE Part A (2) & Part B (3) — Vishing & OTP Frauds",
        why_scam="Scammers create panic ('account under attack' / 'cancel transaction') to trick you into reading out your bank/UPI OTP.",
        what_to_do="Never share any OTP or verification code with anyone, even if they claim to be bank security.",
        safe_counterpart="bank_otp: Genuine bank OTP SMSs explicitly warn 'Do not share this OTP with anyone'.",
        ncrp_sub_category="OTP / Credential Harvesting Fraud",
    ),
    "phishing_link": PatternCard(
        pattern_id="phishing_link",
        title="Credential-Stealing Phishing / Lookalike Domain Link",
        is_scam=True,
        rbi_section="RBI BE(A)WARE Part A (1) — Phishing Links",
        why_scam="Uses misspelled, homoglyph, or shortened links mimicking trusted brands to steal banking logins and card details.",
        what_to_do="Do not click the link or enter credentials. Navigate directly to the official website or app.",
        safe_counterpart="Genuine alerts use verified official domains.",
        ncrp_sub_category="Phishing / Lookalike Domain Fraud",
    ),
    "romance_scam": PatternCard(
        pattern_id="romance_scam",
        title="Online Romance / Overseas Partner Money-Request Scam",
        is_scam=True,
        rbi_section="RBI BE(A)WARE Part A (10) — Social Media Impersonation",
        why_scam="Fraudsters build rapid emotional trust posing as overseas doctors/professionals, then request money for flights, visas, or customs.",
        what_to_do="Never transfer money or gift cards to someone you have only met online.",
        safe_counterpart="personal_chat: Normal personal messages from known contacts do not request urgent wire transfers from strangers.",
        ncrp_sub_category="Social Media Impersonation / Romance Fraud",
    ),
    "family_emergency": PatternCard(
        pattern_id="family_emergency",
        title="Fake Relative-in-Trouble / Hospital Emergency Scam",
        is_scam=True,
        rbi_section="RBI BE(A)WARE Part A (10) — Impersonation Fraud",
        why_scam="Scammers impersonate a friend/relative in a sudden accident or overseas arrest demanding immediate UPI/wire transfer.",
        what_to_do="Pause and call your relative directly on their known phone number before sending any money.",
        safe_counterpart="personal_chat: Verify urgent money requests via a direct voice/video call.",
        ncrp_sub_category="Impersonation / Emergency Wire Fraud",
    ),
    "credit_card_points": PatternCard(
        pattern_id="credit_card_points",
        title="Expiring Credit Card Reward Points Phishing Scam",
        is_scam=True,
        rbi_section="RBI BE(A)WARE Part A (1) — Phishing Links",
        why_scam="Lures cardholders with 'expiring reward points' to a fake redemption site that harvests card number, CVV, and OTP.",
        what_to_do="Do not click third-party redemption links. Redeem points only inside your bank's official app.",
        safe_counterpart="promo_marketing: Official bank reward alerts direct you to the bank's own app.",
        ncrp_sub_category="Credit/Debit Card Phishing Fraud",
    ),
    "lottery_prize": PatternCard(
        pattern_id="lottery_prize",
        title="Lottery / KBC / Lucky-Winner Advance-Fee Scam",
        is_scam=True,
        rbi_section="RBI BE(A)WARE Part A (12) — Lottery Frauds",
        why_scam="Announces an unexpected lottery or iPhone win and asks for processing, tax, or shipping fees upfront.",
        what_to_do="Do not pay any fee or share bank details. Delete and block the sender.",
        safe_counterpart="Genuine contests never charge upfront fees to claim a prize.",
        ncrp_sub_category="Lottery / Prize Fraud",
    ),
    "unknown_contact": PatternCard(
        pattern_id="unknown_contact",
        title="Suspicious Unsolicited Financial / Investment Outreach",
        is_scam=True,
        rbi_section="RBI BE(A)WARE Part C — Due Diligence Before Financial Commitments",
        why_scam="Unsolicited cold messages pitching 'special investment plans' or easy money are common openers for Pig-Butchering / task scams.",
        what_to_do="Do not share personal/financial details or move to Telegram. Verify independently or ignore.",
        safe_counterpart="personal_chat: Messages from people you know personally.",
        ncrp_sub_category="Unsolicited Financial Lure / Suspicious Contact",
    ),
    "other_scam": PatternCard(
        pattern_id="other_scam",
        title="Suspected Financial / Cyber Fraud Pattern",
        is_scam=True,
        rbi_section="RBI BE(A)WARE Part C — General Financial Safety Precautions",
        why_scam="Exhibits coercive, deceptive, or credential-harvesting behavior consistent with Indian cyber fraud.",
        what_to_do="Do not pay, click links, or share OTP/PIN. Verify via official channels and report on 1930 / cybercrime.gov.in.",
        safe_counterpart="safe_legitimate",
        ncrp_sub_category="Online Financial Fraud",
    ),
    "safe_legitimate": PatternCard(
        pattern_id="safe_legitimate",
        title="Genuine / Safe Communication",
        is_scam=False,
        rbi_section="RBI BE(A)WARE Part C — General Cyber Hygiene",
        why_scam="No scam indicators found; matches legitimate transactional, service, or personal communication.",
        what_to_do="No urgent action required. Always remember RBI's golden rule: never share OTP, PIN, or CVV.",
        safe_counterpart="safe_legitimate",
        ncrp_sub_category="Not Applicable",
    ),
}


def get_pattern_card(pattern_id: str) -> PatternCard:
    """Return canonical PatternCard for a pattern_id, falling back safely."""
    key = (pattern_id or "").strip().lower()
    if key in PATTERN_LIBRARY:
        return PATTERN_LIBRARY[key]
    if key in {"bank_otp", "txn_alert", "utility_bill_genuine", "delivery_update", "account_service", "personal_chat", "promo_marketing", "job_update", "other_safe"}:
        return PATTERN_LIBRARY["safe_legitimate"]
    return PATTERN_LIBRARY["other_scam"]


def is_valid_pattern_id(pattern_id: str) -> bool:
    return (pattern_id or "").strip().lower() in PATTERN_LIBRARY
