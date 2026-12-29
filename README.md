# Kavach — AI Scam & Spam Protection Agent for India

> **Live Demo (Google Cloud Run — `asia-south1`):** https://kavach-983582119402.asia-south1.run.app  
> **API Docs:** https://kavach-983582119402.asia-south1.run.app/docs

**Kavach** ("shield") is a privacy-first AI agent that detects scam and spam messages across **English and multiple Indian languages** (Hindi, Telugu, Tamil, Kannada, Malayalam, Bengali, Marathi, Gujarati, plus code-mixed Hinglish & Tenglish) and proactively responds according to the **RBI BE(A)WARE Guidelines** (`BEAWARE07032022.pdf`) and **RBI 5-Calendar-Day Fraud Liability Rules (effective 1 January 2027)**.

## Architecture (Three Checks, One Answer)

1. **Step 1 · Read (`google-genai` / `gemini-3.8-flash`)**: Processes screenshots, SMS text, payment links, or voice notes strictly in memory (`Part.from_bytes`), detects language, and extracts UPI IDs, phone numbers, URLs, amounts, claimed entities, and transaction references.
2. **Step 2 · Check (Deterministic Rule Engine)**: Flags lookalike/typosquatted domains, shortened URLs, `.apk`/screen-share requests, UPI collect-to-receive traps, artificial urgency, personal mobile numbers impersonating banks/utilities/police, and OTP/PIN/CVV requests. Enforces an asymmetric risk floor (missed scams are treated as strictly worse than false alarms).
3. **Step 3 · Judge (`google-antigravity` / `gemini-4-hydrogen`)**: Orchestrates tool calls against the curated **RBI BE(A)WARE Scam Pattern Library** (Parts A, B, and C + modern Indian archetypes), produces a structured verdict (`SCAM`, `SUSPICIOUS`, or `SAFE`), cites the matched RBI precaution, drafts a proactive safe response, and pre-fills a **1930 / `cybercrime.gov.in` (NCRP)** complaint.
4. **Speak (`google-genai` / `gemini-omni-1.2-flash`)**: Generates calm, clear spoken explanations in Telugu, Hindi, English, and other Indian languages directly in memory.

## Privacy by Design

- All uploaded screenshots, voice notes, and text messages are processed **strictly in RAM**.
- Zero database persistence, zero disk writes for user payloads, and Antigravity built-in filesystem/shell tools are disabled.

## Quick Start

### 1. Backend (FastAPI)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy ..\.env.example .env
# Add your GEMINI_API_KEY in backend/.env
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend (React + Vite)

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

### 3. Run Locally with Docker

```bash
docker build -t kavach .
docker run -p 8080:8080 -e GEMINI_API_KEY="YOUR_GEMINI_API_KEY" kavach
```

Open `http://localhost:8080`.

### 4. Build & Deploy to Google Cloud Run

```bash
gcloud run deploy kavach \
  --source . \
  --project YOUR_GCP_PROJECT_ID \
  --region asia-south1 \
  --no-invoker-iam-check \
  --memory 2Gi \
  --cpu 2 \
  --timeout 300 \
  --set-env-vars "GEMINI_API_KEY=YOUR_GEMINI_API_KEY"
```

*(Replace `YOUR_GCP_PROJECT_ID` and `YOUR_GEMINI_API_KEY` with your own Google Cloud Project ID and Google AI Studio API key. If `GEMINI_API_KEY` is omitted, Kavach still runs in deterministic RBI BE(A)WARE rule-engine mode.)*
