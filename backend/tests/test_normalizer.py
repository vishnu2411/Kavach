"""Unit tests for Upgrade Phase 1: allowlists, homoglyphs, defang URLs, Indic numerals & currency."""

from app.core.allowlists import detect_impersonated_brand, is_official_domain
from app.schemas.pipeline import LanguageCode, ScriptType
from app.services.normalizer import (
    detect_script_and_language,
    extract_amounts,
    extract_domain,
    extract_phone_numbers,
    extract_upi_ids,
    extract_urls,
    normalize_indic_digits,
    refang_url,
)


def test_refang_urls_and_domains():
    assert refang_url("hxxps://sbi-kyc-verify[.]in/login") == "https://sbi-kyc-verify.in/login"
    assert extract_domain("hxxp://induslnd-fd-secure[.]in/kyc") == "induslnd-fd-secure.in"
    urls = extract_urls("Update now at hxxps://echallan-parivahan[.]info/pay or quickcash-loan[.]in/app[.]apk")
    assert "https://echallan-parivahan.info/pay" in urls
    assert "quickcash-loan.in/app.apk" in urls


def test_homoglyph_and_brand_impersonation():
    brand, kind = detect_impersonated_brand("induslnd-fd-secure.in")
    assert brand == "indusind"
    assert kind == "homoglyph"

    assert is_official_domain("uidai.gov.in") is True
    assert is_official_domain("irctc.co.in") is True
    assert is_official_domain("flipkart.com") is True
    assert detect_impersonated_brand("uidai.gov.in") == (None, "")
    assert detect_impersonated_brand("onlinesbi.sbi") == (None, "")

    assert detect_impersonated_brand("pmkisan-gov.co")[0] == "pmkisan"
    assert detect_impersonated_brand("incometax-refund.co")[0] == "incometax"


def test_bengali_and_devanagari_numerals_and_indian_units():
    assert normalize_indic_digits("₹২৫ লক্ষ") == "₹25 লক্ষ"
    amounts = extract_amounts("অভিনন্দন! আপনি ₹২৫ লক্ষ জিতেছেন। ₹৫০০ প্রসেসিং ফি দিন।")
    values = [a.amount_inr for a in amounts]
    assert 2_500_000.0 in values
    assert 500.0 in values


def test_hinglish_omitted_currency_and_telugu_lakhs():
    amounts_hi = extract_amounts("Turant 50,000 bhej dijiye hospital ke liye")
    assert any(a.amount_inr == 50_000.0 for a in amounts_hi)

    amounts_te = extract_amounts("మీకు 2 లక్షలు లాటరీ వచ్చింది")
    assert any(a.amount_inr == 200_000.0 for a in amounts_te)


def test_masked_and_unmasked_indian_phones():
    phones = extract_phone_numbers("Call officer 98XXXXXX21 or +91-98765-43210 immediately.")
    assert "98XXXXXX21" in phones
    assert "+919876543210" in phones


def test_upi_extraction_excludes_emails():
    upis = extract_upi_ids("Pay to fraud@okaxis or upi://pay?pa=scam@ybl&am=5000 (not support@gmail.com)")
    assert "fraud@okaxis" in upis
    assert any(u.startswith("upi://pay?") for u in upis)
    assert "support@gmail.com" not in upis


def test_script_and_language_detection():
    assert detect_script_and_language("CBI se bol raha hoon. Aapka parcel hold hai.") == (
        ScriptType.LATIN,
        LanguageCode.HINGLISH,
    )
    assert detect_script_and_language("మీ కరెంట్ బిల్లు కట్ అవుతుంది") == (
        ScriptType.TELUGU,
        LanguageCode.TE,
    )
