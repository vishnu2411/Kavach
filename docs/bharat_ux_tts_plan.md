# Task 4 Plan: Regional TTS, "Elder View" UI & Official Alternative Cards

## 1. Deliverables
1. `app/services/tts_service.py` — Stateless `TTSProvider` supporting Google Cloud TTS / Sarvam Bulbul with `audio/mpeg` streaming and strict text-length cap (<= 600 chars).
2. `app/api/tts.py` — `POST /tts` endpoint returning streamed MP3 bytes (in-memory, `Cache-Control: no-store`).
3. `app/core/official_alternatives.py` — Static verified safe-verification cards mapped by `pattern_id` and impersonated sector.
4. React UI Components:
   - `ElderViewToggle` + `PreferredLanguageSelector` (`te`, `hi`, `ta`, `kn`, `ml`, `bn`, `mr`, `en`).
   - `AudioExplainerBar` (auto-play on user gesture/verdict, large replay button, Web Speech API fallback).
   - `OfficialAlternativeCard` rendered directly below the verdict.

## 2. Execution Steps
- [ ] **Step 1:** Extend Step 3 (`Judge`) to accept `preferred_output_language` so an English/Hinglish scam can be explained in Telugu/Tamil/Hindi/etc.
- [ ] **Step 2:** Implement `tts_service.py` with voice mapping for all 8 dataset languages (`en-IN`, `hi-IN`, `te-IN`, `ta-IN`, `kn-IN`, `ml-IN`, `bn-IN`, `mr-IN`) and concise speech-friendly text formatting (e.g., reading `1930` as `"one nine three zero"` / localized digits).
- [ ] **Step 3:** Build `official_alternatives.py` and include `official_alternative` inside the `/analyze` JSON response.
- [ ] **Step 4:** Build React `ElderView` layout and test readability at 360px mobile viewport width + screen-reader / audio playback on mobile Chrome.

## 3. Definition of Done
- Sending an English `electricity_disconnection` SMS with `preferred_output_language="te"` returns Telugu explanation + plays clear Telugu MP3 audio in < 2 seconds.
- Every `SCAM` / `SUSPICIOUS` verdict displays a sector-matched Official Alternative Card with zero third-party links.