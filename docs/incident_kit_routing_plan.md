# Task 5 Plan: Smart Incident Kit & `1930` vs. Sanchar Saathi Routing

## 1. Deliverables
1. `app/core/bank_helplines.py` — Verified directory of major Indian bank fraud/card-block helplines & NCRP category mappings for each `pattern_id`.
2. `app/services/incident_kit.py` — Deterministic generator building `IncidentKit` from `(ReadResult, CheckResult, JudgeResult, user_loss_status)`.
3. `app/schemas/pipeline.py` updates: `IncidentLossStatus` (`UNKNOWN`, `ATTEMPT_ONLY`, `MONEY_LOST_OR_OTP_SHARED`) + `IncidentKit` schema.
4. React Components:
   - `LossTriagePrompt` (*"Did you already send money, share an OTP/PIN, or install an app?"* — Yes / No).
   - `GoldenHourEmergencyKit` (1930 dial button, RBI 5-calendar-day dual-reporting checklist, bank-freeze steps, copyable NCRP packet).
   - `ChakshuTafcopKit` (pre-filled Sanchar Saathi Chakshu fields + TAFCOP link when `fake SIM` / `Aadhaar` scam detected).

## 2. Execution Steps
- [ ] **Step 1:** Map every `pattern_id` to its NCRP sub-category (e.g., `upi_collect_refund` → *UPI Fraud*, `digital_arrest` → *Online Cyber Trafficking / Impersonation*, `sextortion` → *Cyber Blackmailing/Sextortion*).
- [ ] **Step 2:** Implement `incident_kit.py` outputting clean, copy-ready fields (extracted suspect phone, UPI ID, URL, amount, timestamp placeholder, and concise incident narrative).
- [ ] **Step 3:** Add `POST /incident-kit` (or embed `incident_kit` inside `/analyze` + allow dynamic re-generation when the user toggles *"I paid / shared OTP"* vs. *"I haven't paid"*).
- [ ] **Step 4:** Build React `GoldenHourEmergencyKit` and `ChakshuTafcopKit` with one-click copy buttons and client-side printable summary.

## 3. Definition of Done
- Selecting *"No, I haven't paid"* on a `digital_arrest` or `electricity_disconnection` scam routes directly to the **Sanchar Saathi Chakshu** pre-filled kit (plus **TAFCOP** if fake-SIM/Aadhaar threat is present).
- Selecting *"Yes, money lost / OTP shared"* switches immediately to **Golden-Hour Emergency Mode** (`1930` + `cybercrime.gov.in` + RBI 5-calendar-day dual-reporting checklist + detected bank freeze steps).