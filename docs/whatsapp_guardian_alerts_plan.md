# Task 6 Plan: Stateless WhatsApp Bot & Metadata-Only Guardian Alerts

## 1. Deliverables
1. `app/api/whatsapp_webhook.py` — Meta WhatsApp Cloud API verification (`GET`) + signature-verified handler (`POST`) with in-memory `wamid` TTL deduplication.
2. `app/services/whatsapp_client.py` — Async `httpx` client for Graph API media download (in-memory `BytesIO`), text reply, and voice-note reply.
3. `app/services/guardian_alert.py` — Redacted alert formatter + opt-in metadata-only Guardian notifier (zero raw payload forwarding).
4. React UI additions:
   - **"Alert Family Member" one-tap WhatsApp share button** (strips sensitive text/entities).
   - **Guardian Pairing Modal** (optional opt-in alert channel with explicit privacy notice explaining only scam category + timestamp are shared).

## 2. Execution Steps
- [ ] **Step 1:** Implement `whatsapp_webhook.py` with HMAC-SHA256 (`X-Hub-Signature-256`) validation and 5-minute in-memory `wamid` idempotency cache.
- [ ] **Step 2:** Wire text, image (including `qr_scanner`), and audio (`audio_service`) messages into the core `Read -> Check -> Judge` pipeline.
- [ ] **Step 3:** Format WhatsApp-friendly replies (emoji verdict header, max 3 bullets, `1930` / `Chakshu` quick guidance, plus optional TTS voice note).
- [ ] **Step 4:** Implement `guardian_alert.py` with strict PII-stripping unit tests proving zero raw message text, phone numbers, or URLs ever appear in Guardian alert payloads.
- [ ] **Step 5:** End-to-end test using Meta WhatsApp Sandbox test number with English SMS, Telugu screenshot with QR code, and Hinglish `digital_arrest` voice note.

## 3. Definition of Done
- Forwarding a suspicious message, QR screenshot, or voice note to the Kavach WhatsApp bot returns a localized verdict + voice note in < 5 seconds with zero database/log persistence.
- Guardian alerts contain strictly `{category, severity, timestamp}` and pass automated PII-leakage tests.