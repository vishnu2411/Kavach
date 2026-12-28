"""Official Indian government, banking, UPI, utility, and e-commerce domain allowlists & homoglyph detection."""

from __future__ import annotations

# Verified official domains for Indian institutions (reduces false positives on genuine alerts)
OFFICIAL_BRAND_DOMAINS: dict[str, set[str]] = {
    # Banks
    "sbi": {"sbi.co.in", "onlinesbi.sbi", "onlinesbi.com", "yonosbi.com"},
    "hdfc": {"hdfcbank.com", "hdfcbank.net.in"},
    "icici": {"icicibank.com"},
    "axis": {"axisbank.com"},
    "indusind": {"indusind.com"},
    "kotak": {"kotak.com", "kotakbank.com"},
    "pnb": {"pnbindia.in"},
    "bob": {"bankofbaroda.in"},
    "canara": {"canarabank.com"},
    "unionbank": {"unionbankofindia.co.in"},
    "idfc": {"idfcfirstbank.com"},
    "yesbank": {"yesbank.in"},
    # Regulators & Payments
    "rbi": {"rbi.org.in", "cms.rbi.org.in"},
    "npci": {"npci.org.in"},
    "sebi": {"sebi.gov.in"},
    "irdai": {"irdai.gov.in"},
    "trai": {"trai.gov.in"},
    "paytm": {"paytm.com"},
    "phonepe": {"phonepe.com"},
    "gpay": {"pay.google.com"},
    "bharatpe": {"bharatpe.com"},
    "cred": {"cred.club"},
    # Government & Public Services
    "parivahan": {"parivahan.gov.in", "echallan.parivahan.gov.in"},
    "incometax": {"incometax.gov.in", "incometaxindia.gov.in"},
    "uidai": {"uidai.gov.in", "myaadhaar.uidai.gov.in"},
    "digilocker": {"digilocker.gov.in"},
    "passportindia": {"passportindia.gov.in"},
    "pmkisan": {"pmkisan.gov.in"},
    "epfo": {"epfindia.gov.in"},
    "cybercrime": {"cybercrime.gov.in"},
    "sancharsaathi": {"sancharsaathi.gov.in"},
    "indiapost": {"indiapost.gov.in"},
    "irctc": {"irctc.co.in"},
    "lic": {"licindia.in"},
    "fastag": {"ihmcl.co.in", "npci.org.in"},
    # Major Indian E-Commerce / Couriers / Utilities (common in genuine SAFE alerts)
    "flipkart": {"flipkart.com"},
    "amazon": {"amazon.in", "amazon.com"},
    "myntra": {"myntra.com"},
    "swiggy": {"swiggy.com"},
    "zomato": {"zomato.com"},
    "bluedart": {"bluedart.com"},
    "delhivery": {"delhivery.com"},
    "dtdc": {"dtdc.in"},
    "fedex": {"fedex.com"},
    "dhl": {"dhl.com"},
    "bescom": {"bescom.karnataka.gov.in"},
    "tsspdcl": {"tsspdcl.in"},
    "tangedco": {"tangedco.org"},
    "mahadiscom": {"mahadiscom.in"},
    "bses": {"bsesdelhi.com"},
    "tatapower": {"tatapower.com"},
}

ALL_OFFICIAL_DOMAINS: set[str] = {
    domain for domains in OFFICIAL_BRAND_DOMAINS.values() for domain in domains
}

TRUSTED_GOV_SUFFIXES: tuple[str, ...] = (".gov.in", ".nic.in", ".rbi.org.in")

SHORTENER_DOMAINS: set[str] = {
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "cutt.ly", "rb.gy",
    "is.gd", "ow.ly", "shorturl.at", "tiny.cc", "rebrand.ly", "s.id",
    "wa.me", "t.me",
}

SUSPICIOUS_TLDS: set[str] = {
    ".xyz", ".top", ".buzz", ".click", ".loan", ".work", ".gq",
    ".tk", ".ml", ".cf", ".ga", ".vip", ".icu", ".shop", ".online",
    ".site", ".info", ".co", ".net", ".cc", ".live",
}

# Common homoglyph / visual confusable characters used in Indian brand spoofing
_CONFUSABLE_MAP = str.maketrans({
    "0": "o",
    "1": "i",
    "l": "i",
    "5": "s",
    "3": "e",
    "4": "a",
    "@": "a",
    "$": "s",
})


def is_official_domain(host: str, allowed: set[str] | None = None) -> bool:
    """Return True if host is an official Indian gov domain or in the verified allowlist."""
    normalized = host.lower().strip(".")
    if normalized.startswith("www."):
        normalized = normalized[4:]
    if not normalized:
        return False

    if allowed is not None:
        return any(normalized == d or normalized.endswith(f".{d}") for d in allowed)

    if any(normalized.endswith(suffix) for suffix in TRUSTED_GOV_SUFFIXES):
        return True
    return any(normalized == d or normalized.endswith(f".{d}") for d in ALL_OFFICIAL_DOMAINS)


def _levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        curr = [i] + [0] * len(b)
        for j, cb in enumerate(b, start=1):
            cost = 0 if ca == cb else 1
            curr[j] = min(curr[j - 1] + 1, prev[j] + 1, prev[j - 1] + cost)
        prev = curr
    return prev[-1]


def detect_impersonated_brand(host: str) -> tuple[str | None, str]:
    """
    Detect if a non-official host impersonates a known Indian brand via:
    1. Exact brand substring in a non-official domain (e.g., `sbi-kyc-verify.in`, `pmkisan-gov.co`)
    2. Homoglyph / confusable substitution (e.g., `induslnd-fd-secure.in` -> `indusind`)
    3. Close Levenshtein typosquat on a domain label (distance == 1 for brands >= 5 chars)

    Returns (brand_name_or_None, match_kind: "exact_substring" | "homoglyph" | "typosquat" | "").
    """
    normalized = host.lower().strip(".")
    if normalized.startswith("www."):
        normalized = normalized[4:]
    if not normalized or is_official_domain(normalized):
        return None, ""

    parts = normalized.split(".")
    registrable = ".".join(parts[:-1]) if len(parts) > 1 else normalized
    tokens = [tok for seg in registrable.split(".") for tok in seg.split("-") if tok]
    confusable_host = registrable.translate(_CONFUSABLE_MAP)
    confusable_tokens = [tok.translate(_CONFUSABLE_MAP) for tok in tokens]

    for brand, official_set in OFFICIAL_BRAND_DOMAINS.items():
        if is_official_domain(normalized, official_set):
            continue
        if len(brand) <= 3:
            if brand in tokens:
                return brand, "exact_substring"
        elif brand in registrable:
            return brand, "exact_substring"

    for brand, official_set in OFFICIAL_BRAND_DOMAINS.items():
        if len(brand) < 4 or is_official_domain(normalized, official_set):
            continue
        brand_conf = brand.translate(_CONFUSABLE_MAP)
        if brand_conf in confusable_tokens or (len(brand) >= 5 and brand_conf in confusable_host):
            return brand, "homoglyph"

    for brand, official_set in OFFICIAL_BRAND_DOMAINS.items():
        if len(brand) < 5 or is_official_domain(normalized, official_set):
            continue
        for tok in tokens:
            if abs(len(tok) - len(brand)) <= 1 and _levenshtein(tok, brand) == 1:
                return brand, "typosquat"

    return None, ""
