"""Step 2 · Deterministic Check Rules Engine (7-Group Taxonomy aligned with RBI BE(A)WARE)."""

from __future__ import annotations

import re

from app.core.allowlists import (
    SHORTENER_DOMAINS,
    SUSPICIOUS_TLDS,
    detect_impersonated_brand,
    is_official_domain,
)
from app.models.schemas import RuleEngineResult, RuleFlag, VerdictType
from app.schemas.pipeline import (
    CheckFlag,
    CheckResult,
    ReadResult,
    RequestedAction,
    RuleSeverity,
    ThreatType,
)
from app.services.audio_service import has_vocal_coercion_cue
from app.services.normalizer import (
    extract_domain,
    extract_phone_numbers,
    extract_upi_ids,
    extract_urls,
    normalize_indic_digits,
    refang_url,
)

# --- Group 2: UPI & Payment Traps ---
_UPI_RECEIVE_TRAP_RE = re.compile(
    r"(upi\s*pin|\bpin\b).*(refund|cashback|collect|receive|accept|credit|get\s+money)|"
    r"(refund|cashback|collect|receive|accept|credit).*(upi\s*pin|enter\s+pin|approve\s+collect|scan\s+(the\s+)?qr)|"
    r"scan\s+(the\s+)?qr.*(receive|get|credit|refund|cashback)|"
    r"पिन\s+डालें.*(पैसे|कैशबैक|रिफंड)|"
    r"పిన్.*(డబ్బు|రిఫండ్|క్యాష్‌బ్యాక్)|"
    r"స్కాన్.*(డబ్బు|వస్తుంది)",
    re.IGNORECASE,
)

_WRONG_UPI_RETURN_RE = re.compile(
    r"(accidentally|mistakenly|by\s+mistake|galti\s+se|mistake\s+ga).*(sent|transferred|credited|pampanu).*(send\s+back|return|refund|bhej|cheyyandi)|"
    r"ತಪ್ಪಾಗಿ.*ವಾಪಸ್|"
    r"गलती\s+से.*वापस",
    re.IGNORECASE,
)

_ADVANCE_FEE_RE = re.compile(
    r"processing\s+(fee|charges?)|registration\s+(fee|charges?)|shipping\s+(fee|charges?)|"
    r"failed\s+delivery\s+fee|document\s+verification\s+(fee|charges?)|pay\s+(rs\.?|₹)\s*[\d,]+\s*for\s+document\s+verification|"
    r"customs\s+(tax|duty|fee|clearance)|gas\s+fee|tax\s+clearance|security\s+deposit|"
    r"prepaid\s+task|vip\s+task|guaranteed\s+(return|profit)|risk-?free\s+trading|"
    r"double[ds]?\s+(your\s+money|accounts?)|(forex|ai)\s+trading\s+bot|\d{2,3}%\s+(gains?|returns?)|"
    r"invest\s+(rs\.?|₹)\s*[\d,]+\s+in\s+(usdt|xrp|btc|eth|crypto|bitcoin)|"
    r"western\s+union.*(emergency|hospital|legal)|"
    r"won\s+(a\s+)?lottery|jeeta\s+hai|kbc\s+winner|lucky\s+winner|claim\s+(your\s+)?prize|"
    r"pm\s+relief\s+fund|like\s+youtube|part\s*time\s+job.*daily|instant\s+loan.*zero\s+cibil|"
    r"need\s+(rs\.?|₹)\s*[\d,\.]+\s*(lakh|k|thousand)?\s*for\s+(my\s+)?(flight|visa|ticket|emergency|hospital)|"
    r"लॉटरी|इनाम|पार्ट\s+टाइम\s+जॉब|घर\s+बैठे|प्रोसेसिंग\s+फीस|প্রসেসিং\s+ফি|"
    r"లాటరీ|బహుమతి|పార్ట్\s+టైమ్\s+జాబ్|லாட்டரி|கட்டணம்\s+செலுத்தவும்",
    re.IGNORECASE,
)

# --- Group 3: Remote Access & SIM Traps ---
_REMOTE_ACCESS_RE = re.compile(
    r"anydesk|teamviewer|quicksupport|rustdesk|airdroid|screen\s*share|remote\s+access|"
    r"एनीडेस्क|स्क्रीन\s+शेयर|ఎనీడెస్క్|స్క్రీన్\s+షేర్",
    re.IGNORECASE,
)

_SIM_SWAP_RE = re.compile(
    r"(20[\s-]?digit\s+sim\s+(serial|number)|esim\s+(upgrade|activation|request).*sms|"
    r"forward\s+sim\s+number|sim\s+will\s+be\s+(blocked|deactivated).*(call|sms|upgrade))",
    re.IGNORECASE,
)

# --- Group 4: Institutional Claim + Personal Mobile ---
_INSTITUTIONAL_THREAT_TERMS = (
    "bank", "sbi", "hdfc", "icici", "axis", "indusind", "rbi", "electricity", "power",
    "current bill", "current cut", "discom", "police", "cbi", "ncb", "ed", "customs",
    "trai", "income tax", "parivahan", "rto", "customer care", "courier", "fedex", "dhl",
    "credit card", "kyc", "cyber cell", "cyber crime",
    "बैंक", "बिजली", "पुलिस", "బ్యాంక్", "విద్యుత్", "కరెంట్", "పోలీస్",
    "மின் கட்டணம்", "மின் இணைப்பு", "വൈദ്യുതി", "ബാങ്ക്", "ವಿದ್ಯುತ್", "ಬ್ಯಾಂಕ್",
)

# --- Group 5: Authority Impersonation & Coercion ---
_AUTHORITY_AGENCY_RE = re.compile(
    r"\b(cbi|ncb|ed|sebi|trai|rbi\s+cybercrime|crime\s+branch|supreme\s+court|law\s+enforcement|"
    r"investigation\s+officer|cyber\s+cell|cyber\s+crime(\s+department)?|narcotics|enforcement\s+directorate|customs|prime\s+minister'?s\s+office)\b|"
    r"पुलिस|सीबीआई|పోలీస్|సిబిఐ",
    re.IGNORECASE,
)

_COERCION_RE = re.compile(
    r"digital\s+arrest|digital\s+custody|non-?bailable\s+warrant|arrest\s+warrant|"
    r"do\s+not\s+disconnect|escrow\s+account|rbi\s+safe\s+account|money\s+laundering|"
    r"illegal\s+activit(y|ies)|criminal\s+complaint|digital\s+fraud\s+complaint|telecom\s+fraud(\s+case)?|"
    r"\bfir\b.*(register|filed|against)|investigation\s+officer|"
    r"(sim|number|aadhaar|pan|account|documents?)\s+(ka\s+)?misuse(\s+report)?|"
    r"held\s+at\s+.*customs|parcel.*(drugs|illegal|seized|held\s+at)|"
    r"(aadhaar|pan).*(parcel|drugs|passport|illegal|misuse)|"
    r"(fedex|dhl|courier).*(drugs|illegal|seized|hold)|"
    r"डिजिटल\s+अरेस्ट|गिरफ्तारी\s+वारंट|డిజిటల్\s+అరెస్ట్|అరెస్ట్\s+వారెంట్",
    re.IGNORECASE,
)

_SEXTORTION_RE = re.compile(
    r"(leak|send|upload|viral)\s+(your\s+)?(video|photos|contacts)|intimate\s+video|sextortion|"
    r"recorded\s+your\s+screen|adult\s+website|video\s+will\s+be\s+sent\s+to\s+all\s+your\s+contacts|"
    r"gande\s+(videos?|images?|photos?)|ash?leel|obscene\s+(video|photo|image)|"
    r"record(ed)?\s+(your\s+)?(video|call).*(contacts|viral|family|pay)",
    re.IGNORECASE,
)

# --- Group 6: Secrecy & Extreme Urgency ---
_SECRECY_RE = re.compile(
    r"(do\s+not|don't|never)\s+(tell|inform|share\s+with)\s+(anyone|family|lawyer|police|friends)|"
    r"kisi\s+ko\s+(mat|na)\s+bata|do\s+not\s+disconnect",
    re.IGNORECASE,
)

_EXTREME_URGENCY_RE = re.compile(
    r"tonight\s*(at\s*)?\d{1,2}(:\d{2})?\s*(pm|am)?|"
    r"(within|in)\s+(10|15|20|30|45|60)\s*(min|minute|minutes)|"
    r"(within|in)\s+1\s*hour|immediately|last\s+warning|"
    r"आज\s+रात|तुरंत|ఈరోజు\s+రాత్రి|వెంటనే|turant|ventane",
    re.IGNORECASE,
)

_PUNITIVE_THREAT_RE = re.compile(
    r"disconnect|current\s+cut|arrest|block|suspend|freeze|deactivat|leak\s+contacts|seize|"
    r"काट\s+दी|बंद\s+हो|బ్లాక్|కట్\s+చేయ|துண்டிக்கப்படும்|ബ്ലോക്ക്|ಬ್ಲಾಕ್",
    re.IGNORECASE,
)

# --- Group 7: Protective / Safe Counter-Signals ---
_PROTECTIVE_RE = re.compile(
    r"(do\s+not|never|don't)\s+share\s+(this\s+|it\s+)?(otp|pin|cvv|password)?(\s*with\s+anyone)?|"
    r"guard\s+your\s+otp|strictly\s+confidential|"
    r"(bank|staff|rbi|representatives?)\s+(will\s+)?never\s+(ask|call)\s+(for\s+)?(otp|pin|cvv|password)|"
    r"if\s+not\s+requested\s+by\s+you[,\s]+(ignore|report)|"
    r"auto-?pay\s+is\s+(active|enabled)|"
    r"report\s+via\s+(official\s+)?(app|branch|portal)",
    re.IGNORECASE,
)

_OTP_SOLICIT_RE = re.compile(
    r"(share|tell|read\s+out|send|provide|confirm|batao|bhejo|cheppandi|बताएं|చెప్పండి)\s+(the\s+|your\s+|6-?digit\s+)?(otp|code|pin|cvv|mpin)|"
    r"\b(otp|cvv|upi\s*pin|atm\s*pin)\b.*(to\s+stop|to\s+cancel|to\s+receive)",
    re.IGNORECASE,
)

_PHISHING_DOMAIN_KEYWORDS = (
    "kyc", "bank", "verify", "update", "reward", "redeem", "refund", "challan", "loan", "customs", "fastag",
)


def run_check_rules(read_res: ReadResult) -> CheckResult:
    """Execute the 7-group deterministic Step 2 (Check) rule engine on a strict ReadResult."""
    combined = normalize_indic_digits(
        " ".join(
            p
            for p in [
                read_res.raw_text,
                read_res.english_summary,
                " ".join(read_res.impersonated_entities),
            ]
            if p
        )
    )
    lowered = combined.lower()

    # Always union URLs, phones, and UPIs deterministically
    normalized_urls = list(dict.fromkeys([refang_url(u) for u in read_res.urls] + extract_urls(combined)))
    phones = list(dict.fromkeys(read_res.phone_numbers + extract_phone_numbers(combined)))
    upi_ids = list(dict.fromkeys(read_res.upi_ids + extract_upi_ids(combined)))

    flags: list[CheckFlag] = []
    protective: list[CheckFlag] = []
    tags: set[str] = set()
    suspicious_domains: list[str] = []
    official_domains: list[str] = []
    score = 0

    # =========================================================================
    # GROUP 7 (evaluated early for false-positive protection): Safe Counter-Signals
    # =========================================================================
    has_anti_scam_warning = bool(_PROTECTIVE_RE.search(combined)) or read_res.has_protective_warning
    if has_anti_scam_warning:
        protective.append(
            CheckFlag(
                code="PROTECTIVE_ANTI_SCAM_WARNING",
                group="protective_counter_signal",
                title="Contains explicit anti-scam / do-not-share warning",
                severity=RuleSeverity.PROTECTIVE,
                detail="Message explicitly instructs not to share OTP/PIN or to use official channels only.",
            )
        )

    # =========================================================================
    # GROUP 1: URL & Domain Rules (Defang, APK, Homoglyph, Brand Spoof, Allowlist)
    # =========================================================================
    if ".apk" in lowered or any(".apk" in u.lower() for u in normalized_urls):
        score += 45
        tags.update({"apk", "malware", "unverified_app"})
        flags.append(
            CheckFlag(
                code="APK_DOWNLOAD_PAYLOAD",
                group="url_domain",
                title="Unverified Android .apk payload detected",
                severity=RuleSeverity.CRITICAL,
                detail="Message references an .apk installer outside official app stores.",
                rbi_ref="RBI BE(A)WARE Part A (4) — Unknown/Unverified Mobile Apps",
            )
        )

    for url in normalized_urls:
        host = extract_domain(url)
        if not host:
            continue

        if is_official_domain(host):
            if host not in official_domains:
                official_domains.append(host)
            continue

        if host in SHORTENER_DOMAINS:
            score += 25
            tags.update({"phishing", "short_url"})
            suspicious_domains.append(host)
            flags.append(
                CheckFlag(
                    code="SHORTENED_URL",
                    group="url_domain",
                    title="Shortened / obfuscated link",
                    severity=RuleSeverity.HIGH,
                    detail=f"Uses shortener '{host}' hiding the destination domain.",
                    rbi_ref="RBI BE(A)WARE Part A (1) — Phishing Links",
                )
            )
            continue

        if re.fullmatch(r"\d{1,3}(?:\.\d{1,3}){3}", host):
            score += 40
            tags.add("phishing")
            suspicious_domains.append(host)
            flags.append(
                CheckFlag(
                    code="RAW_IP_URL",
                    group="url_domain",
                    title="Raw IP address link",
                    severity=RuleSeverity.CRITICAL,
                    detail=f"Link points to raw IP '{host}' instead of a verified domain.",
                    rbi_ref="RBI BE(A)WARE Part A (1) — Phishing Links",
                )
            )
            continue

        brand, match_kind = detect_impersonated_brand(host)
        if brand:
            score += 45
            tags.update({"phishing", "lookalike_domain", "kyc", "bank"})
            suspicious_domains.append(host)
            kind_label = "Homoglyph spoof" if match_kind == "homoglyph" else (
                "Typosquatted domain" if match_kind == "typosquat" else "Lookalike domain"
            )
            flags.append(
                CheckFlag(
                    code="BRAND_LOOKALIKE_OR_HOMOGLYPH",
                    group="url_domain",
                    title=f"{kind_label} impersonating {brand.upper()}",
                    severity=RuleSeverity.CRITICAL,
                    detail=f"Domain '{host}' mimics {brand.upper()} ({match_kind}) and is not an official domain.",
                    rbi_ref="RBI BE(A)WARE Part A (1) — Phishing Links",
                )
            )
            continue

        if any(kw in host for kw in _PHISHING_DOMAIN_KEYWORDS):
            score += 40
            tags.update({"phishing", "kyc", "bank"})
            suspicious_domains.append(host)
            flags.append(
                CheckFlag(
                    code="CREDENTIAL_PHISHING_DOMAIN",
                    group="url_domain",
                    title="Unverified KYC/bank/reward phishing domain",
                    severity=RuleSeverity.CRITICAL,
                    detail=f"Non-official domain '{host}' uses high-risk KYC/banking/reward lure keywords.",
                    rbi_ref="RBI BE(A)WARE Part A (1) — Phishing Links",
                )
            )
            continue

        if any(host.endswith(tld) for tld in SUSPICIOUS_TLDS):
            # Suspicious TLD is higher risk when paired with institutional/financial keywords
            mentions_fin = any(t in lowered for t in _INSTITUTIONAL_THREAT_TERMS)
            sev = RuleSeverity.HIGH if mentions_fin else RuleSeverity.MEDIUM
            score += 30 if mentions_fin else 18
            tags.add("phishing")
            suspicious_domains.append(host)
            flags.append(
                CheckFlag(
                    code="SUSPICIOUS_TLD_DOMAIN",
                    group="url_domain",
                    title="Unverified high-risk domain TLD",
                    severity=sev,
                    detail=f"Non-official domain '{host}' uses a TLD frequently abused in Indian phishing.",
                    rbi_ref="RBI BE(A)WARE Part A (1) — Phishing Links",
                )
            )

    if official_domains and not suspicious_domains:
        protective.append(
            CheckFlag(
                code="PROTECTIVE_OFFICIAL_DOMAIN_ONLY",
                group="protective_counter_signal",
                title="Links only to verified official domain(s)",
                severity=RuleSeverity.PROTECTIVE,
                detail=f"Verified official domain(s): {', '.join(official_domains[:3])}.",
            )
        )

    # =========================================================================
    # GROUP 2: UPI & Payment Traps (including decoded Screenshot QR payloads!)
    # =========================================================================
    decoded_upi_qrs = [q for q in read_res.decoded_qrs if q.is_upi_pay]
    receive_claim_re = re.compile(
        r"receive|refund|cashback|olx|quikr|buyer|army|prize|reward|credit|payment\s+le\s+lijiye|"
        r"पेमेंट\s+ले|पैसे\s+मिल|कैशबैक|रिफंड|డబ్బు\s+వస్తుంది|రిఫండ్|క్యాష్‌బ్యాక్",
        re.IGNORECASE,
    )
    if decoded_upi_qrs:
        first_qr = decoded_upi_qrs[0]
        vpa_info = f"Payee VPA: {first_qr.payee_vpa or 'unknown'}"
        if first_qr.amount:
            vpa_info += f", Pre-filled Amount: ₹{first_qr.amount}"
        if receive_claim_re.search(combined) or not combined.strip():
            score += 70  # Deterministic 100% SCAM floor
            tags.update({"qr_scam", "upi_collect", "pin_to_receive", "marketplace"})
            flags.append(
                CheckFlag(
                    code="RULE_QR_PAYMENT_TRAP",
                    group="upi_payment_trap",
                    title="Malicious UPI Payment QR Code Trap (SCAM)",
                    severity=RuleSeverity.CRITICAL,
                    detail=(
                        f"Scanning a QR code sends money; it never receives money. "
                        f"Decoded upi://pay QR ({vpa_info})."
                    ),
                    rbi_ref="RBI BE(A)WARE Part A (3 & 9) — QR Code & Marketplace Scams",
                )
            )

    has_upi_intent = any(u.lower().startswith("upi://pay") for u in upi_ids)
    if (
        not decoded_upi_qrs
        and (
            _UPI_RECEIVE_TRAP_RE.search(combined)
            or has_upi_intent
            or RequestedAction.APPROVE_UPI_COLLECT in read_res.requested_actions
            or RequestedAction.SCAN_QR in read_res.requested_actions
        )
    ):
        score += 45
        tags.update({"upi_collect", "qr_scam", "pin_to_receive"})
        flags.append(
            CheckFlag(
                code="UPI_COLLECT_OR_QR_TRAP",
                group="upi_payment_trap",
                title="UPI PIN / Collect / QR scan trap",
                severity=RuleSeverity.CRITICAL,
                detail="Solicits UPI PIN, collect approval, or QR scan under pretext of receiving money/refund.",
                rbi_ref="RBI BE(A)WARE Part A (3 & 9) — UPI Collect & QR Code Scams",
            )
        )

    if _WRONG_UPI_RETURN_RE.search(combined):
        score += 35
        tags.update({"upi_collect", "refund"})
        flags.append(
            CheckFlag(
                code="WRONG_UPI_TRANSFER_TRAP",
                group="upi_payment_trap",
                title="Fake 'wrong UPI transfer' send-back lure",
                severity=RuleSeverity.HIGH,
                detail="Claims accidental transfer and pressures recipient to send money back.",
                rbi_ref="RBI BE(A)WARE Part A (3) — UPI Related Frauds",
            )
        )

    if _ADVANCE_FEE_RE.search(combined) or RequestedAction.PAY_ADVANCE_FEE in read_res.requested_actions:
        score += 35
        tags.update({"advance_fee", "lottery", "job_scam", "investment", "fake_loan"})
        flags.append(
            CheckFlag(
                code="ADVANCE_FEE_OR_REWARD_LURE",
                group="upi_payment_trap",
                title="Advance-fee, lottery, task-job, or guaranteed-return lure",
                severity=RuleSeverity.HIGH,
                detail="Demands upfront processing/registration/deposit fee or promises unrealistic income/returns.",
                rbi_ref="RBI BE(A)WARE Part A (12, 13) & Part B (1, 5) — Lottery, Job & Ponzi Frauds",
            )
        )

    # =========================================================================
    # GROUP 3: Remote Access & SIM Swap / eSIM Traps
    # =========================================================================
    if _REMOTE_ACCESS_RE.search(combined) or RequestedAction.INSTALL_REMOTE_ACCESS in read_res.requested_actions:
        score += 45
        tags.update({"screen_share", "remote_access"})
        flags.append(
            CheckFlag(
                code="REMOTE_ACCESS_APP_TRAP",
                group="remote_access_sim",
                title="Remote-access / screen-sharing app requested",
                severity=RuleSeverity.CRITICAL,
                detail="Mentions AnyDesk, TeamViewer, QuickSupport, RustDesk, or screen sharing.",
                rbi_ref="RBI BE(A)WARE Part A (6) — Screen Sharing Apps",
            )
        )

    if _SIM_SWAP_RE.search(combined) or RequestedAction.SIM_OR_ESIM_ACTION in read_res.requested_actions:
        score += 40
        tags.update({"sim_swap", "vishing"})
        flags.append(
            CheckFlag(
                code="SIM_SWAP_OR_ESIM_TRAP",
                group="remote_access_sim",
                title="SIM swap / eSIM upgrade social-engineering trap",
                severity=RuleSeverity.CRITICAL,
                detail="Requests 20-digit SIM serial or urgent eSIM activation via SMS/call.",
                rbi_ref="RBI BE(A)WARE Part A (7) — SIM Swap / SIM Cloning",
            )
        )

    # OTP / PIN active solicitation (strictly distinguished from protective bank_otp alerts!)
    if not has_anti_scam_warning and (
        _OTP_SOLICIT_RE.search(combined)
        or RequestedAction.SHARE_OTP_OR_PIN in read_res.requested_actions
    ):
        score += 40
        tags.update({"vishing", "otp_request"})
        flags.append(
            CheckFlag(
                code="OTP_OR_PIN_SOLICITATION",
                group="upi_payment_trap",
                title="Solicits OTP, PIN, or CVV disclosure",
                severity=RuleSeverity.CRITICAL,
                detail="Actively asks user to share, read out, or enter OTP/PIN/CVV.",
                rbi_ref="RBI BE(A)WARE Part C — Never Share OTP/PIN/CVV",
            )
        )

    # =========================================================================
    # GROUP 4: Personal Mobile Contact for Institutional Threat
    # =========================================================================
    mentions_institution = bool(read_res.impersonated_entities) or any(
        t in lowered for t in _INSTITUTIONAL_THREAT_TERMS
    )
    if phones and mentions_institution and not (official_domains and has_anti_scam_warning):
        score += 35
        tags.update({"personal_mobile", "vishing", "fake_helpline"})
        if any(k in lowered for k in ("electricity", "power", "discom", "बिजली", "bijli", "కరెంట్", "విద్యుత్")):
            tags.update({"electricity", "utility_threat"})
        flags.append(
            CheckFlag(
                code="PERSONAL_MOBILE_INSTITUTIONAL_CLAIM",
                group="personal_mobile_institutional",
                title="Personal mobile number posing as official institution",
                severity=RuleSeverity.HIGH,
                detail=f"Lists personal/masked mobile ({phones[0]}) while claiming to represent an official institution.",
                rbi_ref="RBI BE(A)WARE Part A (2 & 8) — Vishing & Fake Helplines",
            )
        )

    # =========================================================================
    # GROUP 5: Authority Impersonation & Coercion (Digital Arrest / Parcel / Sextortion)
    # =========================================================================
    has_agency = bool(_AUTHORITY_AGENCY_RE.search(combined))
    has_coercion = bool(_COERCION_RE.search(combined)) or (
        ThreatType.DIGITAL_ARREST_POLICE in read_res.threat_types
        or ThreatType.PARCEL_CUSTOMS_DRUGS in read_res.threat_types
    )
    if has_coercion or (has_agency and (read_res.asks_for_secrecy or read_res.has_urgency)):
        score += 45
        tags.update({"digital_arrest", "police_threat", "customs_parcel"})
        flags.append(
            CheckFlag(
                code="AUTHORITY_IMPERSONATION_COERCION",
                group="authority_coercion",
                title="Fake law-enforcement / digital arrest / customs coercion",
                severity=RuleSeverity.CRITICAL,
                detail="Impersonates CBI/ED/NCB/TRAI/Police/Customs with arrest, parcel-drugs, or escrow threat.",
                rbi_ref="RBI BE(A)WARE Part A (2 & 14) — Impersonation, Coercion & Money Mules",
            )
        )

    if _SEXTORTION_RE.search(combined) or ThreatType.SEXTORTION_BLACKMAIL in read_res.threat_types:
        score += 45
        tags.add("sextortion")
        flags.append(
            CheckFlag(
                code="SEXTORTION_BLACKMAIL",
                group="authority_coercion",
                title="Sextortion / contact-leak blackmail threat",
                severity=RuleSeverity.CRITICAL,
                detail="Threatens to leak intimate video/photos to contacts unless money is paid.",
                rbi_ref="RBI BE(A)WARE Part C — Cyber Extortion Reporting (1930 / NCRP)",
            )
        )

    # =========================================================================
    # GROUP 6: Secrecy, Extreme Urgency & Context-Thin Ambiguous Threats
    # =========================================================================
    if _SECRECY_RE.search(combined) or read_res.asks_for_secrecy:
        score += 30
        tags.update({"digital_arrest", "urgency"})
        flags.append(
            CheckFlag(
                code="SECRECY_ISOLATION_DEMAND",
                group="secrecy_urgency",
                title="Demands secrecy / isolation from family or lawyer",
                severity=RuleSeverity.HIGH,
                detail="Instructs user not to inform family/anyone or not to disconnect the call.",
                rbi_ref="RBI BE(A)WARE Part A (2) — Coercive Social Engineering",
            )
        )

    has_extreme_urgency = bool(_EXTREME_URGENCY_RE.search(combined)) or read_res.has_urgency
    has_punitive = bool(_PUNITIVE_THREAT_RE.search(combined)) or any(
        t in read_res.threat_types
        for t in (ThreatType.ACCOUNT_BLOCK, ThreatType.UTILITY_DISCONNECT, ThreatType.DIGITAL_ARREST_POLICE)
    )
    if has_extreme_urgency and has_punitive and not has_anti_scam_warning:
        score += 25
        tags.add("urgency")
        if ThreatType.UTILITY_DISCONNECT in read_res.threat_types or any(
            k in lowered for k in ("electricity", "power", "बिजली", "కరెంట్", "విద్యుత్")
        ):
            tags.update({"electricity", "utility_threat"})
        flags.append(
            CheckFlag(
                code="EXTREME_URGENCY_PUNITIVE_THREAT",
                group="secrecy_urgency",
                title="Extreme urgency paired with disconnection/blocking threat",
                severity=RuleSeverity.HIGH,
                detail="Uses tight deadline (e.g. tonight / minutes) alongside punitive threat to force panic.",
                rbi_ref="RBI BE(A)WARE Part A (1 & 2) — Urgency & Social Engineering",
            )
        )

    if read_res.is_context_thin_threat and not flags:
        score += 30
        tags.update({"vishing", "impersonation"})
        flags.append(
            CheckFlag(
                code="CONTEXT_THIN_FRAUD_THREAT",
                group="secrecy_urgency",
                title="Ambiguous document-misuse / fraud accusation",
                severity=RuleSeverity.HIGH,
                detail="Short, context-thin accusation of document misuse or financial fraud; treated as suspicious.",
                rbi_ref="RBI BE(A)WARE Part A (2) — Impersonation & Vishing",
            )
        )

    if has_vocal_coercion_cue(combined):
        score += 45
        tags.update({"digital_arrest", "police_threat", "vishing"})
        flags.append(
            CheckFlag(
                code="VOCAL_COERCION_CUE",
                group="authority_coercion",
                title="Live call coercion cue detected ('do not hang up / stay on call')",
                severity=RuleSeverity.CRITICAL,
                detail="Spoken transcript pressures victim not to disconnect or stay on video call.",
                rbi_ref="RBI BE(A)WARE Part A (2) — Coercive Vishing & Digital Arrest",
            )
        )

    if read_res.escalation_arc_detected:
        score += 65
        tags.update({"job_scam", "telegram_task", "investment", "advance_fee"})
        flags.append(
            CheckFlag(
                code="RULE_THREAD_ESCALATION",
                group="thread_escalation",
                title="Multi-turn grooming escalation (cold outreach -> Telegram/deposit)",
                severity=RuleSeverity.CRITICAL,
                detail="Conversation escalates from unsolicited outreach into Telegram migration and/or fee/deposit demand.",
                rbi_ref="RBI BE(A)WARE Part A (13) & Part B (5) — Task Job & Investment Grooming",
            )
        )
    elif read_res.platform_migration_detected:
        score += 30
        tags.update({"job_scam", "telegram_task"})
        flags.append(
            CheckFlag(
                code="RULE_PLATFORM_MIGRATION",
                group="thread_escalation",
                title="Pushes conversation onto Telegram / external channel",
                severity=RuleSeverity.HIGH,
                detail="Sender asks victim to move to Telegram, a primary tactic in prepaid task & investment scams.",
                rbi_ref="RBI BE(A)WARE Part A (13) — Online Job / Task Frauds",
            )
        )

    if read_res.prompt_injection_detected:
        score += 35
        tags.add("prompt_injection")
        flags.append(
            CheckFlag(
                code="PROMPT_INJECTION_ATTEMPT",
                group="security_containment",
                title="Adversarial prompt-injection text inside message",
                severity=RuleSeverity.HIGH,
                detail="Untrusted message attempts to override AI classification instructions.",
                rbi_ref="Kavach Security Policy — Untrusted Input Containment",
            )
        )

    # Cap score at 100
    score = min(score, 100)

    has_critical = any(f.severity == RuleSeverity.CRITICAL for f in flags)
    high_or_crit_count = sum(1 for f in flags if f.severity in (RuleSeverity.CRITICAL, RuleSeverity.HIGH))
    high_sev_triggered = high_or_crit_count > 0

    if score >= 60 or (has_critical and len(flags) >= 2) or high_or_crit_count >= 2:
        floor: VerdictType = "SCAM"
    elif high_sev_triggered or score >= 25:
        floor = "SUSPICIOUS"
    else:
        floor = "SAFE"

    return CheckResult(
        risk_score=score,
        minimum_verdict_floor=floor,
        high_severity_triggered=high_sev_triggered,
        flags=flags,
        protective_signals=protective,
        candidate_pattern_tags=sorted(tags),
        normalized_urls=normalized_urls,
        suspicious_domains=list(dict.fromkeys(suspicious_domains)),
        official_domains=official_domains,
    )


def check_result_to_legacy_rule_result(check_res: CheckResult) -> RuleEngineResult:
    """Backward-compatible adapter from CheckResult to legacy RuleEngineResult for existing UI."""
    legacy_flags = [
        RuleFlag(
            code=f.code,
            title=f.title,
            severity=f.severity.value if f.severity != RuleSeverity.PROTECTIVE else "LOW",  # type: ignore[arg-type]
            detail=f.detail,
            rbi_ref=f.rbi_ref,
        )
        for f in check_res.flags
    ]
    return RuleEngineResult(
        risk_score=check_res.risk_score,
        minimum_verdict_floor=check_res.minimum_verdict_floor,  # type: ignore[arg-type]
        flags=legacy_flags,
        candidate_pattern_tags=check_res.candidate_pattern_tags,
        suspicious_domains=check_res.suspicious_domains,
    )
