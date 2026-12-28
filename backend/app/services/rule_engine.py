"""Step 2 · Check — Deterministic Scam Rule Engine aligned with RBI BE(A)WARE."""

from __future__ import annotations

import re
from urllib.parse import urlparse

from app.models.schemas import ExtractedMessage, RuleEngineResult, RuleFlag, VerdictType


# Official Indian banking / payment / govt domains for lookalike detection
OFFICIAL_BRAND_DOMAINS: dict[str, set[str]] = {
    "sbi": {"sbi.co.in", "onlinesbi.sbi", "onlinesbi.com"},
    "hdfc": {"hdfcbank.com"},
    "icici": {"icicibank.com"},
    "axis": {"axisbank.com"},
    "kotak": {"kotak.com"},
    "pnb": {"pnbindia.in"},
    "bob": {"bankofbaroda.in"},
    "rbi": {"rbi.org.in"},
    "npci": {"npci.org.in"},
    "paytm": {"paytm.com"},
    "phonepe": {"phonepe.com"},
    "gpay": {"pay.google.com"},
    "parivahan": {"parivahan.gov.in", "echallan.parivahan.gov.in"},
    "incometax": {"incometax.gov.in"},
    "uidai": {"uidai.gov.in"},
    "indiapost": {"indiapost.gov.in"},
    "cybercrime": {"cybercrime.gov.in"},
}

SHORTENER_DOMAINS = {
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "cutt.ly", "rb.gy",
    "is.gd", "ow.ly", "shorturl.at", "tiny.cc", "rebrand.ly", "s.id",
}

SUSPICIOUS_TLDS = {
    ".xyz", ".top", ".buzz", ".click", ".loan", ".work", ".gq",
    ".tk", ".ml", ".cf", ".ga", ".vip", ".icu", ".shop", ".online", ".site",
}

REMOTE_ACCESS_APPS = [
    "anydesk", "teamviewer", "quicksupport", "rustdesk", "airdroid",
    "screen share", "screenshare", "एनीडेस्क", "स्क्रीन शेयर", "ఎనీడెస్క్", "స్క్రీన్ షేర్",
]

CREDENTIAL_PATTERNS = [
    r"\botp\b", r"\bcvv\b", r"\bupi\s*pin\b", r"\batm\s*pin\b", r"\bcard\s*pin\b",
    r"\bmpin\b", r"share\s+pin", r"enter\s+pin", r"ओटीपी", r"पिन\s*(बताएं|डालें|शेयर)",
    r"ఓటీపీ", r"పిన్\s*(చెప్పండి|ఎంటర్)", r"otp\s*(cheppandi|batao|bhejo|share)",
]

URGENCY_PATTERNS = [
    r"tonight", r"immediately", r"within\s+\d+\s*(min|minute|hour|hr)",
    r"disconnected", r"will\s+be\s+(blocked|suspended|frozen|deactivated|cut)",
    r"last\s+warning", r"urgent\s+action", r"account\s+block",
    r"तुरंत", r"आज\s+रात", r"बंद\s+हो\s+जाएगा", r"ब्लॉक\s+हो\s+जाएगा", r"काट\s+दी\s+जाएगी",
    r"వెంటనే", r"ఈరోజు\s+రాత్రి", r"బ్లాక్\s+అవుతుంది", r"కట్\s+చేయబడుతుంది",
    r"ventane", r"turant", r"aaj\s+raat",
]

ELECTRICITY_PATTERNS = [
    r"electricity", r"power\s+(supply|connection|will\s+be)", r"discom",
    r"बिजली", r"bijli", r"కరెంట్", r"విద్యుత్", r"current\s+cut",
]

DIGITAL_ARREST_PATTERNS = [
    r"digital\s+arrest", r"\bcbi\b", r"\bed\s+(notice|case|officer)\b", r"narcotics",
    r"arrest\s+warrant", r"money\s+laundering", r"customs\s+(seized|department|parcel)",
    r"fedex\s+parcel", r"dhl\s+parcel", r"trai\b.*(block|disconnect)",
    r"डिजिटल\s+अरेस्ट", r"गिरफ्तारी", r"पुलिस\s+केस",
    r"డిజిటల్\s+అరెస్ట్", r"అరెస్ట్\s+వారెంట్", r"పోలీస్\s+కేసు",
]

UPI_RECEIVE_TRAP_PATTERNS = [
    r"(pin|upi\s*pin).*(receive|credit|cashback|refund)",
    r"(receive|credit|cashback|refund).*(pin|approve|collect|scan\s*qr)",
    r"scan\s+(the\s+)?qr.*(receive|get|credit|refund)",
    r"पिन\s+डालें.*(पैसे|कैशबैक|रिफंड)",
    r"పిన్.*(డబ్బు|రిఫండ్|క్యాష్‌బ్యాక్)",
    r"స్కాన్.*(డబ్బు|వస్తుంది)",
]

ADVANCE_FEE_PATTERNS = [
    r"processing\s+fee", r"registration\s+fee", r"security\s+deposit",
    r"prepaid\s+task", r"guaranteed\s+return", r"double\s+your\s+money",
    r"won\s+(a\s+)?lottery", r"kbc\s+winner", r"daily\s+income",
    r"like\s+youtube", r"part\s*time\s+job", r"instant\s+loan.*zero\s+cibil",
    r"लॉटरी", r"इनाम", r"पार्ट\s+टाइम\s+जॉब", r"घर\s+बैठे",
    r"లాటరీ", r"బహుమతి", r"పార్ట్\s+టైమ్\s+జాబ్",
]

OFFICIAL_IMPERSONATION_TERMS = [
    "bank", "sbi", "hdfc", "icici", "axis", "rbi", "electricity", "power", "discom",
    "police", "cbi", "customs", "trai", "income tax", "parivahan", "rto", "customer care",
    "बैंक", "बिजली", "पुलिस", "బ్యాంక్", "విద్యుత్", "కరెంట్", "పోలీస్",
]

INDIAN_MOBILE_REGEX = re.compile(r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)")
URL_REGEX = re.compile(r"(?:https?://|www\.)[^\s<>\"']+", re.IGNORECASE)
UPI_REGEX = re.compile(r"\b[a-zA-Z0-9._-]{2,}@[a-zA-Z]{2,}\b")


def _extract_domain(url: str) -> str:
    candidate = url if url.startswith(("http://", "https://")) else f"http://{url}"
    try:
        parsed = urlparse(candidate)
        host = (parsed.hostname or "").lower().strip(".")
        if host.startswith("www."):
            host = host[4:]
        return host
    except Exception:
        return ""


def _is_official_domain(host: str, allowed: set[str]) -> bool:
    for official in allowed:
        if host == official or host.endswith(f".{official}"):
            return True
    return False


def _matches_any(patterns: list[str], text: str) -> bool:
    return any(re.search(pat, text, re.IGNORECASE) for pat in patterns)


def run_rule_engine(extracted: ExtractedMessage) -> RuleEngineResult:
    """Run deterministic RBI BE(A)WARE checks on extracted message signals."""
    combined_text = " ".join(
        part for part in [extracted.raw_text, extracted.english_summary, extracted.claimed_entity] if part
    )
    lowered = combined_text.lower()

    # Backfill entities via regex in case Step 1 missed any or ran in text-only mode
    urls = list(dict.fromkeys(extracted.urls + URL_REGEX.findall(combined_text)))
    phones = list(dict.fromkeys(extracted.phone_numbers + INDIAN_MOBILE_REGEX.findall(combined_text)))
    upi_ids = list(dict.fromkeys(extracted.upi_ids + UPI_REGEX.findall(combined_text)))

    flags: list[RuleFlag] = []
    tags: set[str] = set()
    suspicious_domains: list[str] = []
    score = 0

    # 1. APK / Malicious app links
    if ".apk" in lowered or any(".apk" in u.lower() for u in urls):
        score += 45
        tags.update({"apk", "malware", "unverified_app"})
        flags.append(
            RuleFlag(
                code="APK_DOWNLOAD_LINK",
                title="Unverified APK file detected",
                severity="CRITICAL",
                detail="Message references an .apk Android package outside official app stores.",
                rbi_ref="RBI BE(A)WARE Part A (4) — Unknown/Unverified Mobile Apps",
            )
        )

    # 2. Screen-sharing / remote access apps
    matched_remote = [app for app in REMOTE_ACCESS_APPS if app in lowered]
    if matched_remote:
        score += 45
        tags.update({"screen_share", "remote_access"})
        flags.append(
            RuleFlag(
                code="REMOTE_ACCESS_APP",
                title="Screen-sharing / remote access app requested",
                severity="CRITICAL",
                detail=f"Mentions remote access tool: {', '.join(matched_remote[:3])}.",
                rbi_ref="RBI BE(A)WARE Part A (6) — Screen Sharing Apps",
            )
        )

    # 3. URL lexical checks: lookalike brands, shorteners, suspicious TLDs, raw IPs
    for url in urls:
        host = _extract_domain(url)
        if not host:
            continue

        if host in SHORTENER_DOMAINS:
            score += 25
            tags.update({"phishing", "short_url"})
            suspicious_domains.append(host)
            flags.append(
                RuleFlag(
                    code="SHORTENED_URL",
                    title="Shortened / obfuscated link",
                    severity="HIGH",
                    detail=f"Uses URL shortener '{host}' which hides the true destination.",
                    rbi_ref="RBI BE(A)WARE Part A (1) — Phishing Links",
                )
            )
            continue

        if re.fullmatch(r"\d{1,3}(?:\.\d{1,3}){3}", host):
            score += 35
            tags.add("phishing")
            suspicious_domains.append(host)
            flags.append(
                RuleFlag(
                    code="RAW_IP_URL",
                    title="Raw IP address link",
                    severity="CRITICAL",
                    detail=f"Link points to raw IP address '{host}' instead of an official domain.",
                    rbi_ref="RBI BE(A)WARE Part A (1) — Phishing Links",
                )
            )
            continue

        # Brand lookalike / typosquatting check
        for brand, official_set in OFFICIAL_BRAND_DOMAINS.items():
            if brand in host and not _is_official_domain(host, official_set):
                score += 45
                tags.update({"phishing", "lookalike_domain", "kyc", "bank"})
                suspicious_domains.append(host)
                flags.append(
                    RuleFlag(
                        code="LOOKALIKE_DOMAIN",
                        title=f"Lookalike domain impersonating {brand.upper()}",
                        severity="CRITICAL",
                        detail=f"Domain '{host}' contains '{brand}' but is not an official {brand.upper()} domain.",
                        rbi_ref="RBI BE(A)WARE Part A (1) — Phishing Links",
                    )
                )
                break

        if any(host.endswith(tld) for tld in SUSPICIOUS_TLDS):
            score += 20
            tags.add("phishing")
            if host not in suspicious_domains:
                suspicious_domains.append(host)
            flags.append(
                RuleFlag(
                    code="SUSPICIOUS_TLD",
                    title="High-risk top-level domain",
                    severity="MEDIUM",
                    detail=f"Domain '{host}' uses a TLD frequently abused in phishing campaigns.",
                    rbi_ref="RBI BE(A)WARE Part A (1) — Phishing Links",
                )
            )

    # 4. UPI Collect-to-Receive / QR Scan trap
    if _matches_any(UPI_RECEIVE_TRAP_PATTERNS, combined_text):
        score += 45
        tags.update({"upi_collect", "qr_scam", "pin_to_receive"})
        flags.append(
            RuleFlag(
                code="UPI_PIN_OR_QR_TO_RECEIVE",
                title="UPI PIN / QR scan trap to 'receive' money",
                severity="CRITICAL",
                detail="Message asks to enter UPI PIN, approve collect, or scan QR to receive funds.",
                rbi_ref="RBI BE(A)WARE Part A (3 & 9) — UPI Collect & QR Code Scams",
            )
        )

    # 5. Digital Arrest / Fake Police / CBI / Customs Parcel
    if _matches_any(DIGITAL_ARREST_PATTERNS, combined_text):
        score += 45
        tags.update({"digital_arrest", "police_threat", "customs_parcel"})
        flags.append(
            RuleFlag(
                code="DIGITAL_ARREST_OR_POLICE_THREAT",
                title="Fake law-enforcement / digital arrest / customs threat",
                severity="CRITICAL",
                detail="Threatens arrest warrant, CBI/ED/TRAI action, or seized courier parcel.",
                rbi_ref="RBI BE(A)WARE Part A (2 & 14) — Impersonation & Coercion",
            )
        )

    # 6. Electricity Disconnection Threat
    if _matches_any(ELECTRICITY_PATTERNS, combined_text) and (
        _matches_any(URGENCY_PATTERNS, combined_text) or bool(phones)
    ):
        score += 40
        tags.update({"electricity", "utility_threat", "personal_mobile"})
        flags.append(
            RuleFlag(
                code="ELECTRICITY_DISCONNECT_THREAT",
                title="Electricity disconnection scam pattern",
                severity="CRITICAL",
                detail="Threatens power disconnection and/or directs victim to a personal mobile number.",
                rbi_ref="RBI BE(A)WARE Part A (2) — Vishing & Utility Impersonation",
            )
        )

    # 7. Credential harvesting (OTP / PIN / CVV)
    if _matches_any(CREDENTIAL_PATTERNS, combined_text) or extracted.asks_for_payment_or_pin:
        # Avoid flagging genuine bank debit/OTP alerts that explicitly warn "DO NOT share OTP"
        warns_not_to_share = bool(
            re.search(r"(do\s+not|never|don't)\s+share\s+(this\s+)?(otp|pin|cvv)", lowered)
        )
        if not warns_not_to_share:
            score += 35
            tags.update({"vishing", "otp_request"})
            flags.append(
                RuleFlag(
                    code="CREDENTIAL_OR_PIN_REQUEST",
                    title="Requests OTP, PIN, CVV, or urgent payment approval",
                    severity="HIGH",
                    detail="Message solicits sensitive banking credentials or payment approval.",
                    rbi_ref="RBI BE(A)WARE Part C — Never Share OTP/PIN/CVV",
                )
            )

    # 8. Personal 10-digit mobile number posing as official bank/utility/police/support
    mentions_official_body = any(term in lowered for term in OFFICIAL_IMPERSONATION_TERMS)
    if phones and mentions_official_body:
        score += 30
        tags.update({"personal_mobile", "vishing", "fake_helpline"})
        flags.append(
            RuleFlag(
                code="PERSONAL_MOBILE_FOR_OFFICIAL_ENTITY",
                title="Personal mobile number posing as official helpline",
                severity="HIGH",
                detail=f"Provides personal 10-digit number ({phones[0]}) while claiming to be an official organization.",
                rbi_ref="RBI BE(A)WARE Part A (2 & 8) — Vishing & Fake Helplines",
            )
        )

    # 9. Artificial urgency / deadline threat
    if _matches_any(URGENCY_PATTERNS, combined_text):
        score += 20
        tags.add("urgency")
        flags.append(
            RuleFlag(
                code="ARTIFICIAL_URGENCY",
                title="Artificial urgency or account-blocking threat",
                severity="MEDIUM",
                detail="Uses countdown deadlines or disconnection/blocking threats to bypass careful checking.",
                rbi_ref="RBI BE(A)WARE Part A (1 & 2) — Urgency & Social Engineering",
            )
        )

    # 10. Advance fee / Lottery / Part-time task / Guaranteed investment
    if _matches_any(ADVANCE_FEE_PATTERNS, combined_text):
        score += 30
        tags.update({"advance_fee", "lottery", "job_scam", "investment", "fake_loan"})
        flags.append(
            RuleFlag(
                code="ADVANCE_FEE_OR_TOO_GOOD_OFFER",
                title="Advance-fee, lottery, task-job, or guaranteed-return lure",
                severity="HIGH",
                detail="Promises unrealistic rewards, part-time task income, or asks for upfront fees.",
                rbi_ref="RBI BE(A)WARE Part A (12, 13) & Part B (1, 5) — Lottery, Job & Ponzi Frauds",
            )
        )

    # Cap score at 100
    score = min(score, 100)

    # Asymmetric safety floor (missed scam is strictly worse than a false alarm)
    has_critical = any(f.severity == "CRITICAL" for f in flags)
    has_high = any(f.severity == "HIGH" for f in flags)

    if score >= 65 or (has_critical and len(flags) >= 2):
        floor: VerdictType = "SCAM"
    elif has_critical or has_high or score >= 25:
        floor = "SUSPICIOUS"
    else:
        floor = "SAFE"

    # Keep extracted entities enriched (non-mutating copy behavior handled by caller if needed)
    _ = upi_ids  # available via extracted + regex

    return RuleEngineResult(
        risk_score=score,
        minimum_verdict_floor=floor,
        flags=flags,
        candidate_pattern_tags=sorted(tags),
        suspicious_domains=list(dict.fromkeys(suspicious_domains)),
    )
