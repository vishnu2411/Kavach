"""Deterministic text, URL defang, Unicode Indian digit, currency, and entity normalizers."""

from __future__ import annotations

import re
from urllib.parse import urlparse

from app.schemas.pipeline import LanguageCode, NormalizedAmount, ScriptType

_INDIC_DIGIT_RANGES: list[int] = [
    0x0966,  # Devanagari (Hindi, Marathi)
    0x09E6,  # Bengali
    0x0A66,  # Gurmukhi
    0x0AE6,  # Gujarati
    0x0B66,  # Odia
    0x0BE6,  # Tamil
    0x0C66,  # Telugu
    0x0CE6,  # Kannada
    0x0D66,  # Malayalam
]

_INDIC_DIGIT_MAP: dict[int, str] = {
    base + d: str(d) for base in _INDIC_DIGIT_RANGES for d in range(10)
}

_DEFANGED_URL_REGEX = re.compile(
    r"(?:(?:hxxps?|https?|ftp)\s*(?:\[:\]|:)//|www(?:\[\.\]|\(\.\)|\.))"
    r"[^\s<>\"']+"
    r"|\b[a-zA-Z0-9-]+(?:\[\.\]|\(\.\))[a-zA-Z]{2,}(?:(?:\[\.\]|\(\.\))[a-zA-Z]{2,})?(?:/[^\s<>\"']*)?",
    re.IGNORECASE,
)

_BARE_DOMAIN_REGEX = re.compile(
    r"\b(?:[a-zA-Z0-9-]+\.)+(?:gov\.in|nic\.in|co\.in|org\.in|net\.in|in|com|org|net|co|info|xyz|top|click|site|online|shop|vip|icu|ly|me|cc)(?:/[^\s<>\"']*)?\b",
    re.IGNORECASE,
)

_INDIAN_PHONE_REGEX = re.compile(
    r"(?<![A-Za-z0-9])(?:\+91[\s-]?)?(?:[6-9]\d{4}[\s-]?\d{5}|[6-9]\d[xX*]{4,6}\d{2,4})(?![A-Za-z0-9])"
)

_UPI_ID_REGEX = re.compile(r"\b[a-zA-Z0-9._-]{2,}@[a-zA-Z]{2,}(?:[a-zA-Z0-9]{0,12})\b")
_UPI_INTENT_REGEX = re.compile(r"upi://pay\?[^\s<>\"']+", re.IGNORECASE)

_UNIT_MULTIPLIERS: dict[str, float] = {
    "crore": 10_000_000.0,
    "crores": 10_000_000.0,
    "cr": 10_000_000.0,
    "करोड़": 10_000_000.0,
    "కోట్లు": 10_000_000.0,
    "కోటి": 10_000_000.0,
    "கோடி": 10_000_000.0,
    "কোটি": 10_000_000.0,
    "lakh": 100_000.0,
    "lakhs": 100_000.0,
    "lac": 100_000.0,
    "lacs": 100_000.0,
    "लाख": 100_000.0,
    "లక్షలు": 100_000.0,
    "లక్ష": 100_000.0,
    "லட்சம்": 100_000.0,
    "লক্ষ": 100_000.0,
    "লাখ": 100_000.0,
    "thousand": 1_000.0,
    "हज़ार": 1_000.0,
    "हजार": 1_000.0,
    "হাজার": 1_000.0,
    "వేలు": 1_000.0,
}

_UNIT_ALT = "|".join(re.escape(k) for k in sorted(_UNIT_MULTIPLIERS.keys(), key=len, reverse=True))
_AMOUNT_REGEX = re.compile(
    rf"(?:(?:₹|rs\.?|inr)\s*([\d,]+(?:\.\d{{1,2}})?)(?:\s*({_UNIT_ALT})(?=\s|$|[.,!?;:]))?"
    rf"|\b([\d,]+(?:\.\d{{1,2}})?)\s*({_UNIT_ALT})(?=\s|$|[.,!?;:])"
    rf"|\b(\d{{1,3}}(?:,\d{{2,3}})+)\s*(?:rupees|rs\.?|inr|bhej|transfer|pay|fine|fee|deposit)\b)",
    re.IGNORECASE,
)

_EMAIL_DOMAINS = {"gmail", "yahoo", "outlook", "hotmail", "icloud", "protonmail", "rediffmail", "live"}


def normalize_indic_digits(text: str) -> str:
    """Convert Bengali, Devanagari, Telugu, Tamil, Kannada, Malayalam, Gujarati digits to ASCII 0-9."""
    return text.translate(_INDIC_DIGIT_MAP)


def refang_url(raw_url: str) -> str:
    """Normalize defanged URLs (`hxxp://`, `hxxps://`, `[.]`, `(.)`, `[:]`) to standard form."""
    u = raw_url.strip().rstrip(".,;:!?)\"'")
    u = re.sub(r"^hxxps(?=\s*(?:\[:\]|:)//)", "https", u, flags=re.IGNORECASE)
    u = re.sub(r"^hxxp(?=\s*(?:\[:\]|:)//)", "http", u, flags=re.IGNORECASE)
    u = u.replace("[:]", ":")
    u = u.replace("[.]", ".").replace("(.)", ".").replace("[dot]", ".")
    return u


def extract_domain(url: str) -> str:
    """Extract normalized lowercase hostname (without leading www.) from a raw or defanged URL."""
    refanged = refang_url(url)
    candidate = refanged if refanged.startswith(("http://", "https://")) else f"http://{refanged}"
    try:
        parsed = urlparse(candidate)
        host = (parsed.hostname or "").lower().strip(".")
        if host.startswith("www."):
            host = host[4:]
        return host
    except Exception:
        return ""


def extract_urls(text: str) -> list[str]:
    """Extract and refang all URLs (live and defanged) from text."""
    found: list[str] = []
    seen: set[str] = set()
    for match in _DEFANGED_URL_REGEX.findall(text):
        cleaned = refang_url(match)
        if cleaned and cleaned.lower() not in seen:
            seen.add(cleaned.lower())
            found.append(cleaned)
    for match in _BARE_DOMAIN_REGEX.findall(text):
        cleaned = refang_url(match)
        if cleaned and cleaned.lower() not in seen and not any(cleaned.lower() in f.lower() for f in found):
            seen.add(cleaned.lower())
            found.append(cleaned)
    return found


def extract_phone_numbers(text: str) -> list[str]:
    """Extract Indian mobile numbers (including masked forms like 98XXXXXX21) after digit normalization."""
    normalized = normalize_indic_digits(text)
    raw_matches = _INDIAN_PHONE_REGEX.findall(normalized)
    cleaned: list[str] = []
    seen: set[str] = set()
    for m in raw_matches:
        compact = re.sub(r"[\s-]+", "", m)
        if compact not in seen:
            seen.add(compact)
            cleaned.append(compact)
    return cleaned


def extract_upi_ids(text: str) -> list[str]:
    """Extract UPI IDs (excluding common email providers) and upi://pay intents."""
    found: list[str] = []
    seen: set[str] = set()

    for intent in _UPI_INTENT_REGEX.findall(text):
        if intent not in seen:
            seen.add(intent)
            found.append(intent)

    for candidate in _UPI_ID_REGEX.findall(text):
        handle = candidate.split("@", 1)[1].lower()
        if handle in _EMAIL_DOMAINS or "." in handle:
            continue
        if candidate.lower() not in seen:
            seen.add(candidate.lower())
            found.append(candidate)
    return found


def extract_amounts(text: str) -> list[NormalizedAmount]:
    """Extract monetary amounts including Indic digits (e.g. '₹২৫ লক্ষ' -> 2500000.0) and Hinglish omissions."""
    normalized = normalize_indic_digits(text)
    results: list[NormalizedAmount] = []
    seen_spans: set[str] = set()

    for match in _AMOUNT_REGEX.finditer(normalized):
        span = match.group(0).strip()
        if span in seen_spans:
            continue
        seen_spans.add(span)

        num_str = match.group(1) or match.group(3) or match.group(5)
        unit_str = (match.group(2) or match.group(4) or "").lower().strip()
        val: float | None = None
        if num_str:
            try:
                base = float(num_str.replace(",", ""))
                mult = _UNIT_MULTIPLIERS.get(unit_str, 1.0)
                val = base * mult
            except ValueError:
                val = None
        results.append(NormalizedAmount(raw_span=span[:64], amount_inr=val))
    return results[:10]


def detect_script_and_language(text: str) -> tuple[ScriptType, LanguageCode]:
    """Fast deterministic script & coarse language detector for fallback and unioning."""
    scripts_found: list[tuple[ScriptType, LanguageCode]] = []
    if re.search(r"[\u0C00-\u0C7F]", text):
        scripts_found.append((ScriptType.TELUGU, LanguageCode.TE))
    if re.search(r"[\u0900-\u097F]", text):
        scripts_found.append((ScriptType.DEVANAGARI, LanguageCode.HI))
    if re.search(r"[\u0B80-\u0BFF]", text):
        scripts_found.append((ScriptType.TAMIL, LanguageCode.TA))
    if re.search(r"[\u0C80-\u0CFF]", text):
        scripts_found.append((ScriptType.KANNADA, LanguageCode.KN))
    if re.search(r"[\u0D00-\u0D7F]", text):
        scripts_found.append((ScriptType.MALAYALAM, LanguageCode.ML))
    if re.search(r"[\u0980-\u09FF]", text):
        scripts_found.append((ScriptType.BENGALI, LanguageCode.BN))
    if re.search(r"[\u0A80-\u0AFF]", text):
        scripts_found.append((ScriptType.GUJARATI, LanguageCode.GU))

    if len(scripts_found) > 1:
        return ScriptType.MIXED, LanguageCode.MIXED
    if len(scripts_found) == 1:
        return scripts_found[0]

    lowered = text.lower()
    if re.search(r"\b(aapka|aapke|turant|karein|bhej|dijiye|hai|hain|mein|kijiye|khata|bijli|bol raha)\b", lowered):
        return ScriptType.LATIN, LanguageCode.HINGLISH
    if re.search(r"\b(cheppandi|cheyandi|veldam|kaluddam|ventane|meeku|dabbu|mee|nundi)\b", lowered):
        return ScriptType.LATIN, LanguageCode.TENGLISH
    if re.search(r"[a-zA-Z]", text):
        return ScriptType.LATIN, LanguageCode.EN
    return ScriptType.UNKNOWN, LanguageCode.UNKNOWN
