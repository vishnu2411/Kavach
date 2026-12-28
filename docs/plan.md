# Kavach — Implementation Plan (`plan.md`)

> **Workflow Phase:** 2 — Plan  
> **Derived From:** `research.md` + 3-Slide Kavach Solution Pitch  
> **Stack:** Python 3.11+ · **FastAPI** · **Google Antigravity SDK (`google-antigravity`)** · **Google GenAI SDK (`google-genai`)** · **React (Vite + TypeScript + Tailwind)**  
> **Core Guarantee:** Privacy by design — all inputs (text, screenshots, audio) processed strictly in memory; zero database or disk persistence of user messages.

---

## 1. System Architecture

```text
┌───────────────────────────────────────────────────────────────────────────┐
│                          React Frontend (Vite/TS)                         │
│  • Input: Paste SMS/Link | Upload Screenshot | Record/Upload Voice Note   │
│  • Language Selector: Telugu (te) | Hindi (hi) | English (en)             │
│  • Live Step Progress (SSE): Read ✓ → Check ✓ → Judge ✓                  │
│  • Output Card: Verdict Badge | Reasons + Audio Player | 1930 NCRP Draft  │
└───────────────────────────────┬───────────────────────┬───────────────────┘
                                │ POST /api/v1/analyze  │ POST /api/v1/speak
                                ▼ (multipart/in-memory) ▼ (text + lang)
┌───────────────────────────────────────────────────────────────────────────┐
│                        FastAPI Backend (In-Memory)                        │
│                                                                           │
│  ┌─────────────────────────────────────────────────────────────────────┐  │
│  │ Step 1 · READ — Google GenAI SDK (`google-genai`)                   │  │
│  │ • Model: `gemini-3.8-flash`                                         │  │
│  │ • Multimodal input (`Part.from_bytes` for PNG/JPG/WAV/MP3/OGG/text) │  │
│  │ • Structured Pydantic output → `ExtractedMessage`                   │  │
│  └──────────────────────────────┬──────────────────────────────────────┘  │
│                                 ▼                                         │
│  ┌─────────────────────────────────────────────────────────────────────┐  │
│  │ Steps 2 & 3 · CHECK & JUDGE — Google Antigravity SDK                │  │
│  │ • `Agent(LocalAgentConfig(model="gemini-4-hydrogen", ...))`         │  │
│  │ • Built-in FS/Shell tools DISABLED; `save_dir=None` (RAM only)      │  │
│  │ • Lifecycle Hooks (`@hooks.post_tool_call`) → stream SSE progress   │  │
│  │ • Registered Custom Tools:                                          │  │
│  │    1. `run_scam_rule_engine` (Step 2 deterministic checks)          │  │
│  │    2. `search_scam_patterns` (in-memory Indian scam library)        │  │
│  │    3. `generate_1930_complaint_draft` (pre-filled NCRP fields)      │  │
│  │ • `response_schema=KavachVerdict` → validated JSON verdict          │  │
│  └──────────────────────────────┬──────────────────────────────────────┘  │
│                                 ▼                                         │
│  ┌─────────────────────────────────────────────────────────────────────┐  │
│  │ Voice Explanation · SPEAK — Google GenAI SDK (`google-genai`)       │  │
│  │ • Model: `gemini-3.8-flash-tts` (or `gemini-3.8-flash-lite-tts`)    │  │
│  │ • `response_modalities=["AUDIO"]` + regional language instructions  │  │
│  │ • Streams in-memory WAV/MP3 audio directly to React                 │  │
│  └─────────────────────────────────────────────────────────────────────┘  │
└───────────────────────────────────────────────────────────────────────────┘