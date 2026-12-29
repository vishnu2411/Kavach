# Task 4 Research: Regional TTS Read-Aloud, "Elder View" UI & Zero-Trust Official Alternatives

## 1. Objective
Fulfill Slide 1 & Slide 3's *"in your own language, out loud, for first-time digital users"* mission across all 8+ dataset languages (`te`, `hi`, `ta`, `kn`, `ml`, `bn`, `mr`, `en`) while helping users build safe habits via Zero-Trust Official Alternative Cards.

## 2. Indian Vernacular Text-to-Speech (`TTS`) Options

### 2.1 Requirements
- Must clearly pronounce **Indian English loanwords inside regional speech** (e.g., `"OTP"`, `"UPI PIN"`, `"Cyber Crime 1930"`, `"KYC"`, `"AnyDesk"` inside Telugu, Hindi, Tamil, Kannada, Malayalam, Bengali, and Marathi sentences).
- Must work cleanly on low-end Android phones over 4G with small audio payloads (MP3/Opus, < 80 KB per response).

### 2.2 Provider Comparison (2026)
1. **Google Cloud Text-to-Speech / Gemini-TTS:** Supports Indian languages including Hindi (`hi-IN`), Telugu (`te-IN`), Tamil (`ta-IN`), Marathi (`mr-IN`), Bengali (`bn-IN`), and Kannada (`kn-IN`)—and pairs naturally with an existing Google Cloud / Gemini stack.
2. **Sarvam AI (`Bulbul v3` / `v4`):** Supports 11 Indian languages (Hindi, Tamil, Telugu, Bengali, Malayalam, Marathi, Kannada, Gujarati, Punjabi, Odia, and Indian English) with voices trained specifically for Indian prosody and Hinglish/code-mixed pronunciation.
3. **Open-Weights / Self-Hosted Option (`AI4Bharat IndicF5`):** Supports 11 Indian languages under MIT license if zero external audio API calls are required.
4. **Client Fallback (`window.speechSynthesis`):** Free browser fallback if TTS API quota is unavailable, though regional voice availability varies across Android WebViews.

**Recommended Architecture:** Abstract behind a `TTSProvider` interface in FastAPI (`SarvamTTS` or `GoogleCloudTTS` primary, returning base64/streamed MP3 directly from memory—never saved to disk—with React `speechSynthesis` fallback).

## 3. "Elder View" Low-Literacy UI Principles
- **Cognitive Overload Risk:** First-time digital users and panicked elders under a `digital_arrest` or `electricity_disconnection` threat cannot parse multi-column debug JSON, confidence percentages, or dense paragraphs.
- **"Elder View" Toggle (Persisted only as a local UI preference in `localStorage`, zero user data):**
  - **Auto-Read-Aloud:** Automatically plays the regional voice explanation when `verdict == "SCAM"` or `"SUSPICIOUS"` (with a large Play/Stop audio button).
  - **Single Verdict Banner:** Giant color-coded badge (`RED = SCAM / खतरा / మోసం`, `AMBER = SUSPICIOUS`, `GREEN = SAFE`).
  - **2-Line "Why" + 1 Big Action Button:** Uses >= 18–20px readable typography, iconography, and max 3 bullet steps.
  - **Language Selector Sync:** User can lock their preferred output language (e.g., Telugu), so even if a scammer sends an English SMS (`seed-b055c5a9c0` electricity scam), Kavach explains the threat and speaks aloud in **Telugu**.

## 4. Zero-Trust "Official Alternative" Cards
- Telling a user *"This electricity SMS is fake"* leaves them thinking *"Wait, what if my power really gets cut?"*
- For every impersonated category, dynamically render a verified **Safe Verification Card** (no external random links—only verified official portals/methods):
  - **Electricity / Utility (`electricity_disconnection`):** *"Check your bill directly inside your official state DISCOM app, Bharat BillPay (BBPS), or GPay/PhonePe Electricity Bill section—never call a 10-digit personal mobile number."*
  - **Bank KYC / Card Block (`kyc_account_block`, `phishing_link`, `otp_request`):** *"Open your official bank app directly (never via SMS link) or dial the toll-free number printed on the back of your debit/credit card."*
  - **Courier / Customs (`courier_illegal_parcel`):** *"Track parcels only on `indiapost.gov.in` or the official courier app. Indian Customs/Police never demand penalty payments on WhatsApp or call."*
  - **Police / CBI / NCB (`digital_arrest`):** *"Indian law has NO concept of 'Digital Arrest' or online video interrogation. Hang up immediately and verify at your nearest local police station."*