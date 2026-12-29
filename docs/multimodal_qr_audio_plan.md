# Task 3 Plan: QR Decoding, Voice Notes, Multi-Turn Threads & Speakerphone Guard

## 1. Deliverables
1. `app/services/qr_scanner.py` — In-memory OpenCV + `pyzbar` QR decoder & `upi://pay` parser.
2. `app/services/audio_service.py` — Audio MIME validation, size/duration guardrails, and Gemini multimodal Step 1 integration.
3. `app/api/analyze.py` extensions:
   - Image upload pipeline merges `qr_scanner` output into `ReadResult` & `CheckResult`.
   - `POST /analyze/audio` for voice notes / call recordings.
   - `POST /analyze/thread` for up to 5 ordered screenshots/messages.
   - `WS /ws/live-call` for rolling 10s Speakerphone Guard chunks.
4. React UI extensions:
   - Multi-image dropzone (ordered 1..5).
   - Voice-note upload / record button.
   - "Live Call Guard" mode with fullscreen red alert overlay & haptic warning.

## 2. Detailed Implementation Steps

### Phase A: QR Code Decoding in Screenshots
- [ ] Add `opencv-python-headless` and `pyzbar` to `requirements.txt` (verify `libzbar0` in Dockerfile).
- [ ] Implement `qr_scanner.scan_bytes(image_bytes) -> List[DecodedQR]`:
  - Parse `upi://pay` parameters (`pa`, `pn`, `am`, `cu`, `tn`).
  - Pass decoded URLs and `pa` VPAs directly into `ReadResult.urls` / `ReadResult.upi_ids` and set `ReadResult.contains_qr_code = True`.
- [ ] Add `RULE_QR_PAYMENT_TRAP` (`HIGH`) in `check_rules.py` when a decoded `upi://pay` QR co-occurs with refund/OLX/buyer/prize/reward claims.
- [ ] Unit-test with synthetic QR screenshots (including rotated/low-res WhatsApp crops).

### Phase B: Voice Notes & Multi-Turn Threads
- [ ] Add MIME allowlist (`audio/ogg`, `audio/mpeg`, `audio/wav`, `audio/mp4`, `audio/webm`) and 5 MB memory cap in `audio_service.py`.
- [ ] Update `read_service.py` to accept `audio_bytes` or `List[image_bytes]` (ordered frames) with `ReadResult` schema.
- [ ] Add `escalation_arc_detected: bool` and `platform_migration_detected: bool` (e.g., WhatsApp/SMS → Telegram) to `ReadResult` for `/analyze/thread`.
- [ ] Add `RULE_THREAD_ESCALATION` (`HIGH`) in `check_rules.py` when cold outreach escalates into Telegram migration + fee/deposit ask.

### Phase C: Speakerphone Guard (`WS /ws/live-call`)
- [ ] Build React `useLiveCallGuard` hook recording rolling 10s chunks via `MediaRecorder` (`audio/webm;codecs=opus`).
- [ ] In FastAPI `/ws/live-call`, maintain only a transient sliding buffer (last 2 chunks in RAM, cleared immediately on WebSocket close).
- [ ] Emit instant JSON alert packets (`{alert_level, matched_pattern_id, banner_text}`) without waiting for full call completion.

## 3. Definition of Done
- Scanning an OLX/refund screenshot with an embedded `upi://pay` QR explicitly displays the decoded payee VPA + amount and triggers `SCAM` with explanation *"Scanning a QR code sends money; it never receives money."*
- Uploading a Hinglish `digital_arrest` voice note transcribes and flags it identically to `call_transcript` text rows.
- Closing the `/ws/live-call` WebSocket leaves zero audio buffers or temp files on disk/RAM.