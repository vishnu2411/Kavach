"""Pre-filled 1930 Helpline & cybercrime.gov.in (NCRP) complaint draft builder."""

from __future__ import annotations

from datetime import datetime, timezone

from app.models.schemas import (
    ExtractedMessage,
    MatchedPattern,
    Ncrp1930Draft,
    VerdictType,
)


def build_ncrp_1930_draft(
    extracted: ExtractedMessage,
    verdict: VerdictType,
    matched_patterns: list[MatchedPattern],
    primary_category: str = "Online Financial Fraud",
    primary_sub_category: str = "Suspicious Communication / Attempted Fraud",
) -> Ncrp1930Draft:
    """Build a structured, copy-ready 1930 & NCRP complaint draft in memory."""
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    if extracted.already_paid:
        urgency_banner = (
            "GOLDEN HOUR ALERT: Call 1930 IMMEDIATELY to freeze the recipient mule account, "
            "and notify your bank right away to lock cards/UPI."
        )
    elif verdict == "SCAM":
        urgency_banner = (
            "Check Before You Pay: Do NOT transfer money or call back. "
            "You can still report these suspect numbers/links on cybercrime.gov.in or Chakshu (sancharsaathi.gov.in)."
        )
    else:
        urgency_banner = (
            "If you suspect fraud or lose money, call 1930 immediately or file a report at cybercrime.gov.in."
        )

    pattern_names = [p.pattern_name for p in matched_patterns]
    pattern_summary = ", ".join(pattern_names) if pattern_names else "Suspected Cyber / Financial Fraud"

    indicators_lines: list[str] = []
    if extracted.claimed_entity:
        indicators_lines.append(f"- Claimed Entity: {extracted.claimed_entity}")
    if extracted.phone_numbers:
        indicators_lines.append(f"- Suspect Phone Number(s): {', '.join(extracted.phone_numbers)}")
    if extracted.upi_ids:
        indicators_lines.append(f"- Suspect UPI ID(s): {', '.join(extracted.upi_ids)}")
    if extracted.urls:
        indicators_lines.append(f"- Suspect URL(s): {', '.join(extracted.urls)}")
    if extracted.amounts:
        indicators_lines.append(f"- Amount(s) Mentioned: {', '.join(extracted.amounts)}")
    if extracted.transaction_refs:
        indicators_lines.append(f"- Transaction / UTR Ref(s): {', '.join(extracted.transaction_refs)}")

    indicators_block = "\n".join(indicators_lines) if indicators_lines else "- No explicit phone/UPI/URL extracted."

    excerpt = (extracted.raw_text or extracted.english_summary or "").strip()
    if len(excerpt) > 400:
        excerpt = excerpt[:397] + "..."

    narrative = (
        f"Date/Time of Check: {now_str}\n"
        f"Suspected Fraud Type: {pattern_summary}\n"
        f"Input Channel: {extracted.input_modality.upper()} ({extracted.detected_language})\n"
        f"Financial Loss Occurred: {'YES — Immediate 1930 Golden Hour freeze requested' if extracted.already_paid else 'NO — Blocked before payment'}\n\n"
        f"Suspect Indicators:\n{indicators_block}\n\n"
        f"Message Excerpt:\n\"{excerpt}\"\n\n"
        f"Request: Please investigate and block the above suspect identifiers under NCRP / I4C guidelines."
    )

    return Ncrp1930Draft(
        urgency_banner=urgency_banner,
        incident_category=primary_category,
        incident_sub_category=primary_sub_category,
        suspect_phone_numbers=extracted.phone_numbers,
        suspect_upi_ids=extracted.upi_ids,
        suspect_urls=extracted.urls,
        claimed_entity=extracted.claimed_entity,
        amounts_mentioned=extracted.amounts,
        transaction_refs=extracted.transaction_refs,
        complaint_narrative=narrative,
    )
