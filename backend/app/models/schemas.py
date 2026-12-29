"""Pydantic data models for Kavach's 3-step scam detection pipeline."""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field

from app.core.official_alternatives import OfficialAlternativeCard
from app.schemas.pipeline import CheckResult, IncidentKit, JudgeResult, RagContext, ReadResult


VerdictType = Literal["SCAM", "SUSPICIOUS", "SAFE"]
SeverityType = Literal["CRITICAL", "HIGH", "MEDIUM", "LOW"]
InputModality = Literal["text", "image", "audio", "url"]
SupportedLanguage = Literal["en", "hi", "te", "ta", "kn", "ml", "bn", "mr", "gu"]


class ExtractedMessage(BaseModel):
    """Output of Step 1 (Read): structured entities extracted strictly in memory."""

    raw_text: str = Field(
        default="",
        description="Extracted or transcribed message text in its original language/script.",
    )
    english_summary: str = Field(
        default="",
        description="Concise English translation or summary of the message.",
    )
    detected_language: str = Field(
        default="en",
        description="Detected primary language name or ISO code (e.g., English, Hindi, Telugu, Hinglish, Tenglish).",
    )
    input_modality: InputModality = Field(
        default="text",
        description="Modality of the user submission.",
    )
    upi_ids: list[str] = Field(default_factory=list, description="Extracted UPI IDs (e.g. name@okaxis).")
    phone_numbers: list[str] = Field(default_factory=list, description="Extracted phone numbers.")
    urls: list[str] = Field(default_factory=list, description="Extracted URLs or domains.")
    amounts: list[str] = Field(default_factory=list, description="Extracted monetary amounts (e.g. ₹25,000).")
    claimed_entity: str = Field(
        default="",
        description="Organization, bank, government body, or utility the sender claims to represent.",
    )
    transaction_refs: list[str] = Field(
        default_factory=list,
        description="Extracted UTR, reference IDs, or transaction numbers.",
    )
    asks_for_payment_or_pin: bool = Field(
        default=False,
        description="True if the message asks to pay, scan QR, approve UPI collect, or enter PIN/OTP/CVV.",
    )
    already_paid: bool = Field(
        default=False,
        description="True if the user indicates money has already been debited/transferred.",
    )


class RuleFlag(BaseModel):
    """A single deterministic signal raised by Step 2 (Check)."""

    code: str = Field(description="Machine-readable rule identifier.")
    title: str = Field(description="Short human-readable flag title.")
    severity: SeverityType = Field(description="Risk severity of this signal.")
    detail: str = Field(description="Specific evidence found in the message.")
    rbi_ref: str = Field(
        default="RBI BE(A)WARE Part C — General Precautions",
        description="Relevant RBI BE(A)WARE booklet reference.",
    )


class RuleEngineResult(BaseModel):
    """Output of Step 2 (Check): deterministic rule evaluation."""

    risk_score: int = Field(ge=0, le=100, description="Deterministic risk score from 0 to 100.")
    minimum_verdict_floor: VerdictType = Field(
        description="Asymmetric safety floor: Judge cannot downgrade below this verdict."
    )
    flags: list[RuleFlag] = Field(default_factory=list)
    candidate_pattern_tags: list[str] = Field(default_factory=list)
    suspicious_domains: list[str] = Field(default_factory=list)


class ScamPattern(BaseModel):
    """Curated Indian scam pattern mapped to RBI BE(A)WARE guidelines."""

    id: str
    name: str
    rbi_section: str
    rbi_precaution: str
    rbi_proactive_action: str
    ncrp_category: str
    ncrp_sub_category: str
    severity: SeverityType
    tags: list[str]
    indicators: list[str]
    keywords: list[str]
    safe_reply_en: str


class MatchedPattern(BaseModel):
    """Scam pattern cited by Step 3 (Judge)."""

    pattern_id: str
    pattern_name: str
    rbi_section: str
    rbi_precaution: str
    why_it_matches: str


class RbiProactiveResponse(BaseModel):
    """Proactive response & RBI-aligned guidance for the user."""

    recommended_reply: str = Field(
        description="A safe, firm, non-engaging reply or refusal guidance in the user's selected language (or advice not to reply/block)."
    )
    should_reply_to_sender: bool = Field(
        default=False,
        description="Per RBI guidelines, users should generally NOT engage/click/call back; False when safest action is ignore, block & report.",
    )
    do_now_steps: list[str] = Field(
        default_factory=list,
        description="Immediate actionable steps in the user's chosen language.",
    )
    rbi_golden_rules: list[str] = Field(
        default_factory=list,
        description="Relevant RBI BE(A)WARE precautions cited for this message.",
    )


class Ncrp1930Draft(BaseModel):
    """Pre-filled 1930 Helpline & cybercrime.gov.in (NCRP) complaint draft."""

    helpline_number: str = Field(default="1930")
    portal_url: str = Field(default="https://cybercrime.gov.in")
    rbi_cms_url: str = Field(default="https://cms.rbi.org.in")
    urgency_banner: str = Field(
        description="Golden Hour call-1930 banner if money lost, or 'Report Suspect Indicator' if checked before paying."
    )
    incident_category: str
    incident_sub_category: str
    suspect_phone_numbers: list[str] = Field(default_factory=list)
    suspect_upi_ids: list[str] = Field(default_factory=list)
    suspect_urls: list[str] = Field(default_factory=list)
    claimed_entity: str = Field(default="")
    amounts_mentioned: list[str] = Field(default_factory=list)
    transaction_refs: list[str] = Field(default_factory=list)
    complaint_narrative: str = Field(
        description="Ready-to-paste plain-language incident narrative for cybercrime.gov.in."
    )
    rbi_zero_liability_note: str = Field(
        default=(
            "Per RBI Customer Protection guidelines, report unauthorized electronic "
            "banking transactions to your bank immediately (within 3 working days) "
            "for zero-liability protection and call 1930 within the Golden Hour."
        )
    )


class KavachVerdict(BaseModel):
    """Final structured assessment returned to the React frontend."""

    verdict: VerdictType = Field(description="Final classification: SCAM, SUSPICIOUS, or SAFE.")
    confidence: int = Field(ge=0, le=100, description="Confidence percentage 0-100.")
    response_language: str = Field(description="Language code of the explanation and voice script.")
    headline: str = Field(description="Short, clear verdict headline in the user's selected language.")
    reasons: list[str] = Field(
        description="2-4 plain-language reasons explaining why the message is Scam, Suspicious, or Safe."
    )
    voice_script: str = Field(
        description="Calm, concise 2-3 sentence spoken explanation in the user's selected language for TTS."
    )
    extracted: ExtractedMessage
    rule_result: RuleEngineResult
    read_result: ReadResult | None = Field(
        default=None,
        description="Strict Step 1 (Read) contract output with normalized entities & behavioral signals.",
    )
    check_result: CheckResult | None = Field(
        default=None,
        description="Strict Step 2 (Check) 7-group deterministic rule output including protective signals.",
    )
    rag_context: RagContext | None = Field(
        default=None,
        description="Contrastive pool-split RAG neighbors (top_scam + top_safe).",
    )
    judge_result: JudgeResult | None = Field(
        default=None,
        description="Calibrated Step 3 JudgeResult with continuous scam_risk_score and canonical pattern_id.",
    )
    matched_patterns: list[MatchedPattern] = Field(default_factory=list)
    proactive_response: RbiProactiveResponse
    official_alternative: OfficialAlternativeCard | None = Field(
        default=None,
        description="Zero-trust Official Alternative Card with verified safe portals/helplines.",
    )
    incident_kit: IncidentKit | None = Field(
        default=None,
        description="Smart post-verdict routing kit (1930/NCRP + RBI 5-day rules vs. Sanchar Saathi Chakshu/TAFCOP).",
    )
    ncrp_draft: Ncrp1930Draft
    pipeline_mode: Literal["live_agent", "fallback_rules"] = Field(
        default="live_agent",
        description="Indicates whether live Gemini/Antigravity ran or deterministic fallback was used.",
    )


class SpeakRequest(BaseModel):
    """Request payload for /api/v1/speak TTS synthesis."""

    text: str = Field(min_length=1, max_length=1500)
    language: str = Field(default="en", description="Target language code (en, hi, te, ta, kn, ml, bn, mr, gu).")
