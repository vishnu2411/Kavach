# Task 3 Research: Screenshot QR Decoding, Voice Notes, Multi-Turn Threads & Speakerphone Guard

## 1. Objective
Extend Kavach beyond single-text inputs to cover the three fastest-growing scam surfaces in India:
1. **Malicious UPI QR codes in screenshots** (`army_olx`, `upi_collect_refund` — e.g., *"मैं QR कोड भेज रहा हूँ, स्कैन करके पेमेंट ले लीजिए"*).
2. **Voice notes & call audio** (`call_transcript` patterns like `digital_arrest` and `sextortion`).
3. **Multi-turn conversation escalation** (grooming from `unknown_contact` → `romance_scam` / `task_job` / `investment_group`).

## 2. Technical Analysis

### 2.1 Screenshot QR Code Inspection (`upi://pay`)
- **Why Gemini Vision alone isn't enough:** An LLM can see a QR code visually, but it **cannot reliably decode arbitrary pixel matrices** to read the exact UPI VPA (`pa`), payee name (`pn`), or pre-filled amount (`am`) embedded inside the QR.
- **Hybrid Solution:**
  - Run deterministic QR decoding in Python (`opencv-python-headless` `QRCodeDetector` + `pyzbar` fallback on cropped regions) in memory on every uploaded image.
  - Parse decoded payloads starting with `upi://pay?` using `urllib.parse.parse_qs`:
    - Extract `pa` (payee VPA, e.g., `scammer@okicici`), `pn` (payee name), `am` (amount), `tn` (transaction note).
  - **Hard Rule (`RULE_QR_PAYMENT_TRAP`):** Any `upi://pay` QR code found inside a message claiming to *send you money*, *process a refund*, *pay for an OLX/Quikr item*, or *credit a cashback/prize* is a deterministic **100% `SCAM`** (`upi://pay` **only** debits the scanner).
  - Also scan decoded non-UPI QR URLs through Step 2's URL normalizer and `.apk`/lookalike rules.

### 2.2 Voice Notes & Audio Analysis
- **Direct Multimodal Ingestion:** Gemini (`gemini-2.5-flash`) natively accepts audio bytes (`audio/ogg` for WhatsApp voice notes, `audio/mpeg`, `audio/wav`, `audio/webm`) inside `types.Part.from_bytes`.
- **Two-Stage Audio Safety:**
  - Step 1 (`Read`) transcribes the spoken audio (preserving Hinglish/Tenglish/regional language), extracts spoken phone numbers/agencies, and flags vocal coercion cues (*"call mat kaatna"*, *"stay on video call"*, *"police headquarters"*).
  - Step 2 runs the full deterministic rule suite on the transcript—immediately reusing all `call_transcript` rules built in Task 1.
- **In-Memory Constraint:** Audio buffers are decoded/validated in `io.BytesIO`, capped (e.g., <= 5 MB / 120 seconds for voice notes), and discarded immediately after inference.

### 2.3 "Speakerphone Guard" (Live Call-Scam Stepping Stone)
- **Challenge:** Web browsers cannot intercept raw cellular call audio directly due to OS sandboxing—**unless** the user puts the call on speakerphone and taps "Listen" in Kavach.
- **Architecture:**
  - React captures microphone audio via `MediaRecorder` in rolling **8–10 second WebM/Opus chunks** (with 2-second overlap or rolling 30-second sliding context window sent in-memory via WebSocket `/ws/live-call`).
  - FastAPI runs fast Step 1+2 screening on each rolling buffer:
    - If `RULE_DIGITAL_ARREST_COERCION`, `RULE_OTP_SHARE_REQUEST`, or `RULE_REMOTE_ACCESS_SUPPORT` fires, immediately push a high-contrast fullscreen red warning + vibration (`navigator.vibrate`) + muted visual alert (*"HANG UP NOW — Fake Police / Digital Arrest Scam"*).

### 2.4 Multi-Turn Conversation Thread Analysis
- **Why single-message checks miss grooming scams:** Row `seed-182e383920` (*"नमस्ते, मैंने आपका नंबर एक ग्रुप से लिया है। क्या आप एक बिज़नेस अवसर के बारे में सुनना चाहेंगे?"*) is `SUSPICIOUS` in isolation, but paired with screenshot #2 (*"Join our Telegram group, deposit ₹5,000"*) it becomes a clear `SCAM` (`task_job` / `investment_group`).
- **Design:** Accept `images: List[UploadFile]` (up to 5 chronological screenshots) or `messages: List[str]` in a single stateless `/analyze/thread` request, instruct Step 1 to preserve chronological speaker/message progression, and detect **cross-turn escalation** (`unknown_contact` → `platform_migration_telegram` → `advance_fee`).