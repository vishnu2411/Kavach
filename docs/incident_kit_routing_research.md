# Task 5 Research: Smart Post-Verdict Routing (`1930` / NCRP + RBI 5-Day Rules vs. Sanchar Saathi `Chakshu` & `TAFCOP`)

## 1. Objective
Move from Slide 1's static *"Complaint for 1930 comes pre-filled"* concept to **legally and operationally accurate Indian grievance routing** based on:
1. Whether the user has **already lost money / shared credentials** vs. **only received a scam attempt**.
2. Which specific scam pattern occurred.
3. Current Indian regulatory timelines—specifically the **RBI fraud liability & compensation directions effective 1 January 2027**.

## 2. Official Indian Reporting Channels & Exact Routing Logic

### 2.1 Branch A: No Money Lost & No OTP/PIN Shared (`ATTEMPT_ONLY`)
- **Primary Portal: Sanchar Saathi — Chakshu (`sancharsaathi.gov.in`)**
  - DoT's Chakshu module is built specifically for citizens to report **suspected fraud communications** (calls, SMS, or WhatsApp) involving fake KYC, electricity/gas disconnection, government/police impersonation, sextortion, or lottery scams *before* financial loss occurs.
  - **Fields Kavach pre-fills for Chakshu:** Communication medium (`Call` / `SMS` / `WhatsApp`), extracted scammer phone number/header, suspicious URL, screenshot attachment reminder, and concise incident summary.
- **Secondary Pattern-Specific Tool: Sanchar Saathi — TAFCOP (`sancharsaathi.gov.in`)**
  - Directly counters the *"fake SIM issued on your Aadhaar"* `digital_arrest` script (`indi-f68267c20c`, `indi-f5730a74cc` in CSV).
  - Lets citizens log in with OTP and inspect every mobile number issued against their name/ID and flag `"This is not my number"`.

### 2.2 Branch B: Money Lost, UPI PIN Entered, Remote App Installed, or OTP Shared (`FINANCIAL_LOSS_OR_COMPROMISE`)
- **Primary Emergency Channel: `1930` Helpline & `cybercrime.gov.in` (NCRP / I4C)**
  - Calling `1930` immediately triggers NCRP's golden-hour lien/freeze workflow across banks and payment intermediaries before funds are layered out.
- **Critical Regulatory Urgency — RBI 5-Calendar-Day Reporting Rule (Effective 1 Jan 2027):**
  - Under RBI's revised directions effective 1 January 2027, customers must report unauthorized or fraud transactions within **5 calendar days** to **BOTH** their bank **AND** `1930` / `cybercrime.gov.in`.
  - Even in customer-induced scams (like OTP sharing or digital-arrest coercion), bona fide individuals with total loss up to ₹50,000 may qualify once in a lifetime for **85% compensation (capped at ₹25,000)**—**strictly conditioned** on reporting within 5 calendar days to both the bank and `1930` / `cybercrime.gov.in`.
  - For credit card fraud, banks must provide a temporary shadow reversal within 5 calendar days of the complaint.
- **Bank-Specific Rapid Containment:**
  - If `ReadResult.impersonated_entities` or SMS text names a bank/wallet (SBI, HDFC, ICICI, Axis, Kotak, Canara, PNB, BoB, IndusInd, Paytm, PhonePe, Google Pay), display the exact verified bank freeze/helpline checklist (plus reminder to freeze UPI / uninstall AnyDesk/TeamViewer/.apk immediately).

## 3. Privacy-Preserving Client-Side Incident Kit
- Because Kavach stores **nothing** on the backend, all pre-filled complaint forms (1930/NCRP call script + `cybercrime.gov.in` copy-paste packet + Chakshu summary) are generated ephemerally in the API response and held only in React component state, with one-click **"Copy Complaint Text"** and **"Download Local PDF/Text Summary"** (generated client-side via browser print/Blob).