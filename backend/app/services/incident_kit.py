"""Deterministic Smart Incident Kit & 1930 / NCRP vs. Sanchar Saathi (Chakshu + TAFCOP) Router."""

from __future__ import annotations

from datetime import datetime, timezone

from app.core.bank_helplines import detect_mentioned_banks, get_ncrp_mapping
from app.schemas.pipeline import (
    BankFreezeContact,
    ChakshuPacket,
    ChannelType,
    CheckResult,
    GoldenHourPacket,
    IncidentKit,
    IncidentLossStatus,
    ReadResult,
)


def _infer_medium(channel: ChannelType) -> str:
    if channel in (ChannelType.CALL_TRANSCRIPT, ChannelType.AUDIO):
        return "Call"
    if channel == ChannelType.WHATSAPP:
        return "WhatsApp"
    return "SMS / WhatsApp"


def _needs_tafcop(read_res: ReadResult, matched_pattern_id: str) -> bool:
    if matched_pattern_id in ("digital_arrest", "sim_swap_esim"):
        return True
    lowered = f"{read_res.raw_text} {read_res.english_summary}".lower()
    return any(k in lowered for k in ("aadhaar", "aadhar", "fake sim", "sim ka misuse", "sim will be blocked", "trai"))


def build_incident_kit(
    *,
    read_res: ReadResult,
    check_res: CheckResult | None = None,
    matched_pattern_id: str = "other_scam",
    loss_status: IncidentLossStatus = IncidentLossStatus.UNKNOWN,
) -> IncidentKit:
    """
    Deterministically build an ephemeral IncidentKit containing BOTH:
    - Branch A: Sanchar Saathi Chakshu (+ TAFCOP if fake-SIM/Aadhaar threat) for `ATTEMPT_ONLY`
    - Branch B: Golden-Hour 1930 / NCRP + RBI 5-Calendar-Day (1 Jan 2027) checklist + Bank Freeze for `MONEY_LOST_OR_OTP_SHARED`
    """
    effective_status = (
        IncidentLossStatus.MONEY_LOST_OR_OTP_SHARED
        if read_res.already_paid and loss_status == IncidentLossStatus.UNKNOWN
        else loss_status
    )
    primary_route = (
        "GOLDEN_HOUR_1930"
        if effective_status == IncidentLossStatus.MONEY_LOST_OR_OTP_SHARED
        else "CHAKSHU_SAATHI"
    )

    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    medium = _infer_medium(read_res.channel)
    ncrp_cat, ncrp_sub = get_ncrp_mapping(matched_pattern_id)

    excerpt = (read_res.raw_text or read_res.english_summary or "").strip()
    if len(excerpt) > 360:
        excerpt = excerpt[:357] + "..."

    amounts_str = ", ".join(a.raw_span for a in read_res.amounts) or "None specified"
    phones_str = ", ".join(read_res.phone_numbers) or "Not extracted (add sender number/header)"
    upis_str = ", ".join(read_res.upi_ids) or "None"
    urls_str = ", ".join(read_res.urls) or "None"
    entities_str = ", ".join(read_res.impersonated_entities) or "Unknown / Unspecified"

    chakshu_summary = (
        f"Suspected Fraud Communication Report (Sanchar Saathi Chakshu)\n"
        f"Medium: {medium} | Pattern: {matched_pattern_id}\n"
        f"Claimed Entity: {entities_str}\n"
        f"Suspect Number(s): {phones_str}\n"
        f"Suspect URL(s): {urls_str}\n"
        f"Suspect UPI ID(s): {upis_str}\n"
        f"Message Excerpt: \"{excerpt}\"\n"
        f"Status: No financial loss occurred — reporting proactively to block suspect telecom/URL indicators."
    )
    chakshu = ChakshuPacket(
        communication_medium=medium,
        suspect_numbers=read_res.phone_numbers,
        suspect_urls=read_res.urls,
        suspect_upi_ids=read_res.upi_ids,
        incident_summary=chakshu_summary,
        show_tafcop=_needs_tafcop(read_res, matched_pattern_id),
    )

    rbi_5_day_checklist = [
        "1. Call 1930 IMMEDIATELY (Golden Hour) to trigger NCRP / I4C lien & freeze on recipient mule accounts.",
        "2. Report to BOTH your bank AND 1930 / cybercrime.gov.in within 5 calendar days (mandatory under RBI fraud directions effective 1 January 2027).",
        "3. Customer-Induced Scam Relief (up to ₹50,000 loss): Bona fide individuals reporting within 5 calendar days to BOTH bank and 1930/NCRP may qualify once-in-a-lifetime for 85% compensation (capped at ₹25,000).",
        "4. Credit Card Fraud: Your bank must provide a temporary shadow reversal within 5 calendar days of your complaint.",
    ]

    flag_codes = {f.code for f in (check_res.flags if check_res else [])}
    containment_steps = [
        "Freeze your UPI / debit / credit card immediately using your official bank app or helpline below.",
        "Keep your bank transaction ID / UTR number, debited account number, and exact date/time ready for the 1930 operator.",
    ]
    if "REMOTE_ACCESS_APP_TRAP" in flag_codes or "APK_DOWNLOAD_PAYLOAD" in flag_codes:
        containment_steps.insert(
            0,
            "URGENT DEVICE CONTAINMENT: Turn on Airplane Mode immediately, uninstall AnyDesk/TeamViewer/QuickSupport or the unknown .apk, and change banking passwords from another clean device.",
        )

    detected_banks = detect_mentioned_banks(read_res.impersonated_entities, read_res.raw_text)
    bank_contacts = [
        BankFreezeContact(
            bank_name=b.bank_name,
            toll_free=b.toll_free,
            freeze_steps=b.freeze_steps,
            official_portal=b.official_portal,
        )
        for b in detected_banks
    ]

    ncrp_packet = (
        f"=== 1930 / CYBERCRIME.GOV.IN EMERGENCY INCIDENT PACKET ===\n"
        f"Generated: {now_utc} (Incident Timestamp: [FILL EXACT DATE & TIME OF DEBIT])\n"
        f"NCRP Category: {ncrp_cat} -> {ncrp_sub}\n"
        f"Pattern ID: {matched_pattern_id}\n"
        f"Claimed Entity: {entities_str}\n"
        f"Amount(s) Mentioned: {amounts_str} (Actual Debited Amount: [FILL ₹ AMOUNT])\n"
        f"UTR / Transaction Ref: {', '.join(read_res.transaction_refs) or '[FILL 12-DIGIT UTR / REF NO]'}\n"
        f"Suspect Phone Number(s): {phones_str}\n"
        f"Suspect UPI ID(s): {upis_str}\n"
        f"Suspect URL(s): {urls_str}\n\n"
        f"Incident Narrative:\n"
        f"I received a fraudulent {medium} impersonating {entities_str}. Excerpt: \"{excerpt}\". "
        f"Please initiate immediate Golden-Hour lien/freeze under I4C / CFCFRMS and register this complaint "
        f"within the RBI 5-calendar-day dual-reporting window."
    )

    golden_hour = GoldenHourPacket(
        ncrp_category=ncrp_cat,
        ncrp_sub_category=ncrp_sub,
        rbi_5_day_checklist=rbi_5_day_checklist,
        containment_steps=containment_steps,
        bank_contacts=bank_contacts,
        copyable_ncrp_packet=ncrp_packet,
    )

    return IncidentKit(
        loss_status=effective_status,
        primary_route=primary_route,
        matched_pattern_id=matched_pattern_id,
        chakshu=chakshu,
        golden_hour=golden_hour,
    )
