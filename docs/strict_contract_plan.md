# Kavach Step 1 Implementation Plan: Structured `Read` + Deterministic `Check` + `family`-Grouped Eval

## 1. Deliverables Overview

This plan implements Execution Step 1 in the FastAPI backend and evaluation suite while keeping the React frontend backward-compatible (and exposing richer structured fields for debugging/UI):

1. **Typed Pydantic Contracts (`app/schemas/pipeline.py`)** for Step 1 (`ReadResult`) and Step 2 (`CheckResult`).
2. **Hardened Step 1 Extractor (`app/services/read_service.py`)** using `google-genai` structured outputs + untrusted-input isolation + regex entity unioning.
3. **Normalizers & Deterministic Rules Engine (`app/services/normalizer.py`, `app/services/check_rules.py`)** for defanged URLs, homoglyphs, Indian numbers/currency, UPI/OTP traps, remote-access apps, and authority coercion.
4. **In-Memory Pipeline Endpoint (`app/api/analyze.py`)** wiring Step 1 → Step 2 → (existing Step 3 Judge, enriched with Step 1+2 outputs).
5. **Family-Grouped Evaluation CLI (`eval/run_eval.py`)** running on `dev` and `test` CSV splits with slices by `language`, `script`, `channel`, `pattern_id`, `source`, and `review_flag`.

---

## 2. Proposed File Layout

```text
backend/
├── app/
│   ├── api/
│   │   └── analyze.py              # FastAPI route (in-memory only, zero persistence)
│   ├── core/
│   │   └── allowlists.py           # Official Indian gov, bank, UPI, DISCOM, courier domains
│   ├── schemas/
│   │   └── pipeline.py             # Pydantic models for Step 1 & Step 2
│   └── services/
│       ├── normalizer.py           # Defang URL, Unicode/Bengali/Devanagari digit & currency norm
│       ├── read_service.py         # Step 1: Gemini Structured Output + regex union
│       └── check_rules.py          # Step 2: Deterministic rule engine & risk flags
├── eval/
│   ├── metrics.py                  # Row-level & family-macro metrics + slice breakdowns
│   └── run_eval.py                 # CLI runner against dataset CSV (dev / test)
└── tests/
    ├── test_normalizer.py
    ├── test_check_rules.py
    └── test_read_schema.py