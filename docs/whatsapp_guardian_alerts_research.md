# Task 6 Research: Stateless WhatsApp Bot & Metadata-Only "Guardian Alerts"

## 1. Objective
Execute Slide 3's roadmap milestones (`prototype -> WhatsApp bot -> family alerts for elderly users`) without violating Slide 2's core architectural guarantee: **messages processed in memory, nothing stored**.

## 2. Stateless WhatsApp Cloud API Adapter (`/webhook/whatsapp`)
- **Why WhatsApp is Critical for Bharat:** Elderly and first-time users rarely open a separate web app during a panic; forwarding a suspicious WhatsApp message, screenshot, or voice note to a trusted **"Kavach Check"** WhatsApp contact removes all friction.
- **Zero-Storage Webhook Flow:**
  1. Receive WhatsApp Cloud API webhook payload (`POST /webhook/whatsapp`), verify `X-Hub-Signature-256` using `WHATSAPP_APP_SECRET`.
  2. Return `200 OK` immediately and process in an async background task (so Meta doesn't time out and retry).
  3. Extract message type (`text`, `image`, `audio`):
     - For `image`/`audio`, fetch the temporary media binary via Graph API directly into `io.BytesIO` in memory (no disk tempfiles).
  4. Run the unified Kavach pipeline (`Read` → `Check` → `Judge` → `IncidentKit`).
  5. Reply via WhatsApp Cloud API with:
     - Formatted verdict message + concise *"Why"* & *"What to do"* in the user's language.
     - Optional short regional **TTS voice note** (`audio/ogg` or `audio/mpeg` uploaded ephemerally to WhatsApp Media API and deleted/left unlogged).
  6. **Strict Memory Wipe & Deduplication:** Keep only a short-TTL (e.g., 5-minute) in-memory `wamid` (WhatsApp message ID) set to prevent duplicate webhook processing—never store sender phone numbers, message text, or media bytes.

## 3. Zero-Knowledge "Guardian Alerts" for Elderly Users
- **The Tension:** How do you alert an adult child when an elderly parent is targeted by a high-severity `digital_arrest` or `sextortion` scam *without* storing PII or leaking private message contents?
- **Two Privacy-Preserving Modes:**
  1. **Stateless User-Triggered "Alert Family" Button (Zero PII Stored Anywhere):**
     - Available immediately on the web app & WhatsApp reply (`wa.me/?text=...` pre-filled share link).
     - Generates a **redacted summary** (*"Kavach Warning: A high-confidence Digital Arrest scam was just detected on my phone. Please call me right now to double-check before I transfer any money."*)—raw phone numbers, bank details, or sextortion text are **stripped**.
  2. **Opt-In Tokenized Guardian Webhook (Metadata-Only):**
     - An elder pairs their device once via a cryptographically signed **stateless Guardian Token** (e.g., AES-GCM encrypted payload held client-side or an opaque hashed webhook/Telegram/WhatsApp opt-in ID—no raw message database).
     - When `JudgeResult.verdict == "SCAM"` AND `matched_pattern_id` is in `HIGH_COERCION_PATTERNS` (`digital_arrest`, `sextortion`, `family_emergency`, `fake_customer_care`), fire a **metadata-only alert**:
       - Contains: `{timestamp, severity: "HIGH", category_label: "Digital Arrest / Authority Impersonation"}`
       - **Explicitly omits:** raw message text, screenshots, audio, UPI IDs, and phone numbers.