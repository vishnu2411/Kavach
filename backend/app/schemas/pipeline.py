"""Strict, flat, closed, bounded Pydantic contracts for Step 1 (Read) and Step 2 (Check)."""

from __future__ import annotations

from enum import Enum
from pydantic import BaseModel, ConfigDict, Field


class LanguageCode(str, Enum):
    EN = "en"
    HI = "hi"
    TE = "te"
    TA = "ta"
    KN = "kn"
    ML = "ml"
    BN = "bn"
    MR = "mr"
    GU = "gu"
    HINGLISH = "hinglish"
    TENGLISH = "tenglish"
    MIXED = "mixed"
    UNKNOWN = "unknown"


class ScriptType(str, Enum):
    LATIN = "latin"
    DEVANAGARI = "devanagari"
    TELUGU = "telugu"
    TAMIL = "tamil"
    KANNADA = "kannada"
    MALAYALAM = "malayalam"
    BENGALI = "bengali"
    GUJARATI = "gujarati"
    MIXED = "mixed"
    UNKNOWN = "unknown"


class ChannelType(str, Enum):
    SMS = "sms"
    WHATSAPP = "sms_or_whatsapp"
    CALL_TRANSCRIPT = "call_transcript"
    SCREENSHOT = "screenshot"
    AUDIO = "audio"
    URL = "url"
    UNKNOWN = "unknown"


class RequestedAction(str, Enum):
    CLICK_LINK = "click_link"
    CALL_NUMBER = "call_number"
    SHARE_OTP_OR_PIN = "share_otp_or_pin"
    APPROVE_UPI_COLLECT = "approve_upi_collect"
    SCAN_QR = "scan_qr"
    INSTALL_APK_OR_APP = "install_apk_or_app"
    INSTALL_REMOTE_ACCESS = "install_remote_access"
    TRANSFER_MONEY = "transfer_money"
    PAY_ADVANCE_FEE = "pay_advance_fee"
    JOIN_VIDEO_CALL = "join_video_call"
    SIM_OR_ESIM_ACTION = "sim_or_esim_action"
    NONE = "none"


class ThreatType(str, Enum):
    ACCOUNT_BLOCK = "account_block"
    UTILITY_DISCONNECT = "utility_disconnect"
    DIGITAL_ARREST_POLICE = "digital_arrest_police"
    PARCEL_CUSTOMS_DRUGS = "parcel_customs_drugs"
    LEGAL_OR_TAX_PENALTY = "legal_or_tax_penalty"
    SEXTORTION_BLACKMAIL = "sextortion_blackmail"
    REWARD_OR_JOB_LURE = "reward_or_job_lure"
    NONE = "none"


class RuleSeverity(str, Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    PROTECTIVE = "PROTECTIVE"


class NormalizedAmount(BaseModel):
    """Normalized monetary amount preserving raw span (handles native numerals & lakh/crore)."""

    model_config = ConfigDict(extra="forbid")

    raw_span: str = Field(max_length=64, description="Original amount span as written (e.g. '₹২৫ লক্ষ').")
    amount_inr: float | None = Field(
        default=None,
        description="Numeric value in INR if determinable (e.g. 2500000.0).",
    )


class DecodedQR(BaseModel):
    """Decoded QR code payload extracted deterministically in memory."""

    model_config = ConfigDict(extra="forbid")

    raw_payload: str = Field(max_length=1000)
    is_upi_pay: bool = Field(default=False)
    payee_vpa: str = Field(default="", max_length=128)
    payee_name: str = Field(default="", max_length=140)
    amount: str = Field(default="", max_length=32)
    currency: str = Field(default="INR", max_length=12)
    note: str = Field(default="", max_length=200)


class ReadResult(BaseModel):
    """
    Step 1 (Read) strict contract.
    Flat, closed, bounded schema compatible with Gemini `response_schema`.
    """

    model_config = ConfigDict(extra="forbid")

    raw_text: str = Field(default="", max_length=4000, description="Verbatim extracted/transcribed text.")
    english_summary: str = Field(default="", max_length=800, description="Concise English translation/summary.")
    language: LanguageCode = Field(default=LanguageCode.UNKNOWN)
    script: ScriptType = Field(default=ScriptType.UNKNOWN)
    channel: ChannelType = Field(default=ChannelType.SMS)

    impersonated_entities: list[str] = Field(
        default_factory=list,
        max_length=8,
        description="All organizations, banks, utilities, or agencies claimed by the sender.",
    )
    urls: list[str] = Field(default_factory=list, max_length=15, description="Normalized URLs/domains.")
    phone_numbers: list[str] = Field(
        default_factory=list,
        max_length=15,
        description="Extracted phone numbers including masked forms like 98XXXXXX21.",
    )
    upi_ids: list[str] = Field(default_factory=list, max_length=10, description="Extracted UPI IDs.")
    amounts: list[NormalizedAmount] = Field(default_factory=list, max_length=10)
    transaction_refs: list[str] = Field(default_factory=list, max_length=10)

    requested_actions: list[RequestedAction] = Field(default_factory=list, max_length=8)
    threat_types: list[ThreatType] = Field(default_factory=list, max_length=6)
    has_urgency: bool = Field(default=False, description="True if message uses tight deadline/countdown.")
    asks_for_secrecy: bool = Field(
        default=False,
        description="True if sender tells victim not to inform family, police, or lawyer.",
    )
    has_protective_warning: bool = Field(
        default=False,
        description="True if message explicitly warns 'do not share OTP/PIN' or directs only to official app.",
    )
    is_context_thin_threat: bool = Field(
        default=False,
        description="True for short, ambiguous threats lacking explicit URLs/phones (e.g. 'documents misused for fraud').",
    )
    prompt_injection_detected: bool = Field(
        default=False,
        description="True if untrusted message contains instructions trying to override classification.",
    )
    contains_qr_code: bool = Field(
        default=False,
        description="True if a QR code was decoded from an uploaded screenshot.",
    )
    decoded_qrs: list[DecodedQR] = Field(default_factory=list, max_length=5)
    escalation_arc_detected: bool = Field(
        default=False,
        description="True if a multi-turn thread escalates from cold outreach into platform migration or fee/deposit ask.",
    )
    platform_migration_detected: bool = Field(
        default=False,
        description="True if sender pushes victim from SMS/WhatsApp onto Telegram or another external app.",
    )
    already_paid: bool = Field(default=False)


class CheckFlag(BaseModel):
    """A single deterministic signal or protective counter-signal raised by Step 2 (Check)."""

    model_config = ConfigDict(extra="forbid")

    code: str = Field(max_length=64)
    group: str = Field(max_length=48, description="Rule taxonomy group name.")
    title: str = Field(max_length=140)
    severity: RuleSeverity
    detail: str = Field(max_length=400)
    rbi_ref: str = Field(default="RBI BE(A)WARE Part C — General Precautions", max_length=160)


class CheckResult(BaseModel):
    """Step 2 (Check) deterministic rule output."""

    model_config = ConfigDict(extra="forbid")

    risk_score: int = Field(ge=0, le=100)
    minimum_verdict_floor: str = Field(description="SAFE, SUSPICIOUS, or SCAM (asymmetric floor).")
    high_severity_triggered: bool = Field(
        default=False,
        description="True if any CRITICAL or HIGH deterministic flag fired.",
    )
    flags: list[CheckFlag] = Field(default_factory=list)
    protective_signals: list[CheckFlag] = Field(default_factory=list)
    candidate_pattern_tags: list[str] = Field(default_factory=list)
    normalized_urls: list[str] = Field(default_factory=list)
    suspicious_domains: list[str] = Field(default_factory=list)
    official_domains: list[str] = Field(default_factory=list)


class JudgeVerdict(str, Enum):
    SCAM = "SCAM"
    SUSPICIOUS = "SUSPICIOUS"
    SAFE = "SAFE"


class RagExample(BaseModel):
    """A single retrieved pool-split neighbor (zero dev/test leakage)."""

    model_config = ConfigDict(extra="forbid")

    id: str
    label: str
    pattern_id: str
    language: str
    script: str
    channel: str
    text: str
    similarity: float = Field(ge=-1.0, le=1.0)


class RagContext(BaseModel):
    """Dual-bucket contrastive retrieval context (top_scam + top_safe)."""

    model_config = ConfigDict(extra="forbid")

    top_scam: list[RagExample] = Field(default_factory=list)
    top_safe: list[RagExample] = Field(default_factory=list)
    retrieval_mode: str = Field(default="embedding", description="'embedding' or 'lexical_fallback'")


class JudgeResult(BaseModel):
    """Step 3 (Judge) structured verdict grounded in pool RAG and asymmetric calibration."""

    model_config = ConfigDict(extra="forbid")

    verdict: JudgeVerdict
    confidence: float = Field(ge=0.0, le=1.0)
    scam_risk_score: float = Field(
        ge=0.0,
        le=1.0,
        description="Continuous scam probability (0.0-1.0) used for asymmetric threshold calibration.",
    )
    matched_pattern_id: str = Field(
        max_length=64,
        description="Canonical pattern_id from app.core.pattern_library or 'safe_legitimate'.",
    )
    cited_pattern_name: str = Field(max_length=140)
    reason_english: str = Field(max_length=600)
    reason_user_language: str = Field(max_length=600)
    action_steps_user_language: list[str] = Field(default_factory=list, max_length=5)


class IncidentLossStatus(str, Enum):
    UNKNOWN = "UNKNOWN"
    ATTEMPT_ONLY = "ATTEMPT_ONLY"
    MONEY_LOST_OR_OTP_SHARED = "MONEY_LOST_OR_OTP_SHARED"


class BankFreezeContact(BaseModel):
    model_config = ConfigDict(extra="forbid")

    bank_name: str
    toll_free: str
    freeze_steps: str
    official_portal: str


class ChakshuPacket(BaseModel):
    """Pre-filled Sanchar Saathi Chakshu & optional TAFCOP reporting kit (Branch A: Attempt Only)."""

    model_config = ConfigDict(extra="forbid")

    portal_name: str = Field(default="Sanchar Saathi — Chakshu (DoT)")
    portal_url: str = Field(default="https://sancharsaathi.gov.in")
    communication_medium: str = Field(description="Call, SMS, or WhatsApp")
    suspect_numbers: list[str] = Field(default_factory=list)
    suspect_urls: list[str] = Field(default_factory=list)
    suspect_upi_ids: list[str] = Field(default_factory=list)
    screenshot_reminder: str = Field(
        default="Attach the original SMS/WhatsApp screenshot showing the sender number/header and timestamp."
    )
    incident_summary: str
    show_tafcop: bool = Field(
        default=False,
        description="True when fake-SIM / Aadhaar misuse threat is detected (routes user to TAFCOP).",
    )
    tafcop_note: str = Field(
        default=(
            "Worried about a fake SIM on your Aadhaar? Log in to Sanchar Saathi TAFCOP "
            "(sancharsaathi.gov.in) with OTP to view every mobile number issued in your name "
            "and report 'This is not my number'."
        )
    )


class GoldenHourPacket(BaseModel):
    """Golden-Hour 1930 / NCRP Emergency Kit + RBI 5-Calendar-Day Rules (Branch B: Loss/Compromise)."""

    model_config = ConfigDict(extra="forbid")

    helpline_number: str = Field(default="1930")
    ncrp_portal_url: str = Field(default="https://cybercrime.gov.in")
    ncrp_category: str
    ncrp_sub_category: str
    rbi_5_day_rule_headline: str = Field(
        default="RBI 5-Calendar-Day Dual-Reporting Rule (Effective 1 January 2027)"
    )
    rbi_5_day_checklist: list[str] = Field(default_factory=list)
    containment_steps: list[str] = Field(default_factory=list)
    bank_contacts: list[BankFreezeContact] = Field(default_factory=list)
    copyable_ncrp_packet: str


class IncidentKit(BaseModel):
    """Smart post-verdict grievance routing kit (ephemeral, never stored on backend)."""

    model_config = ConfigDict(extra="forbid")

    loss_status: IncidentLossStatus
    primary_route: str = Field(description="'CHAKSHU_SAATHI' or 'GOLDEN_HOUR_1930'")
    matched_pattern_id: str
    chakshu: ChakshuPacket
    golden_hour: GoldenHourPacket

