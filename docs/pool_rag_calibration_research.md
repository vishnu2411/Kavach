# Task 2 Research: `pool`-Split Pattern RAG & Asymmetric Step 3 (`Judge`) Calibration

## 1. Objective
Upgrade Step 3 (`Judge`) from a static prompt into a retrieval-grounded, asymmetrically calibrated classifier that:
1. Retrieves **both** the closest known `SCAM` patterns and closest `SAFE` lookalikes from the `pool` CSV split.
2. Cites the exact matching `pattern_id` (per Slide 2: *"Compares against a library of known Indian scam patterns and cites the one it matches"*).
3. Enforces Slide 3's asymmetric error preference (*"treating a missed scam as worse than a false alarm"*), actively using `SUSPICIOUS` rather than defaulting ambiguous inputs to `SAFE`.

## 2. Grounding Retrieval on the `pool` Split
- **Zero-Leakage Separation:** Build the retrieval index strictly from rows where `split == "pool"`. Never include `dev` or `test` rows in the vector store.
- **Deduplication by `family`:** Because `pool` contains multiple templated variants per `family` (e.g., `sent-a11641d05f`, `indi-327ea9f3d5`), embedding all rows verbatim causes top-k results to fill up with near-identical variants of a single template.
  - **Solution:** Index **1–2 canonical representatives per `(family, pattern_id)`** (plus all unique `seed_handwritten` regional-script rows), retaining metadata: `{id, text, english_gist, label, pattern_id, language, script, channel}`.
- **Embedding Model Selection:**
  - Use **`gemini-embedding-001`** for text-only `pool` indexing, or **`gemini-embedding-2`** (which maps text, images, and audio into a single unified vector space across 100+ languages with Matryoshka dimension support such as 768/1536) if you later index scam screenshots and voice clips alongside SMS text.
  - Truncating embeddings to 768 dimensions keeps an in-memory NumPy/FAISS index under a few megabytes with sub-10ms cosine lookup and zero external database persistence.
- **Dual-Bucket Contrastive Retrieval (`k_scam=3, k_safe=2`):**
  - Query using the Step 1 `english_gist` + `extracted_text` (cross-lingual matching ensures a Telugu `electricity_disconnection` SMS can still retrieve English/Hindi/Tamil equivalents).
  - Retrieve top-3 `SCAM`/`SUSPICIOUS` matches and top-2 `SAFE` matches so Step 3 explicitly contrasts genuine lookalikes (e.g., `bank_otp` vs. `otp_request`, `utility_bill_genuine` vs. `electricity_disconnection`).

## 3. Asymmetric Calibration (`SCAM` / `SUSPICIOUS` / `SAFE`)
- **Why Confidence Thresholding Matters:** Raw LLM verdicts tend to under-use `SUSPICIOUS` and over-predict `SAFE` on short or noisy inputs (like `review_flag == "scam_pattern_unclear"` or `unknown_contact` lures).
- **Calibration Policy (tuned on `dev`):**
  1. **Rule Floor Enforcement:** Step 3 cannot output `SAFE` if Step 2 set `minimum_verdict_floor` to `SUSPICIOUS` or `SCAM`.
  2. **Threshold Sweep on `dev`:** Output a continuous `scam_probability` (`0.0–1.0`) alongside the categorical verdict, then tune `(t_suspicious, t_scam)` on `dev` (e.g., `p >= 0.65 -> SCAM`, `0.30 <= p < 0.65 -> SUSPICIOUS`, `p < 0.30 -> SAFE`) to maximize **Family-Macro `SCAM` Recall** while capping `SAFE -> SCAM` false positives.
  3. **`SUSPICIOUS` Safety Net:** Short cold-outreach messages (`unknown_contact`) and context-thin threats (`scam_pattern_unclear`) naturally land in `SUSPICIOUS` with cautious advice (*"Verify through an official app before replying or paying"*).

## 4. Citation & Explanation Grounding
- Map each `pattern_id` in the CSV (`digital_arrest`, `electricity_disconnection`, `upi_collect_refund`, `courier_illegal_parcel`, `kyc_account_block`, `sextortion`, `task_job`, `investment_group`, `wrong_upi_transfer`, `army_olx`, `sim_swap_esim`, `fastag_kyc`, `loan_app`, `traffic_challan`, `tax_refund`, `govt_scheme`, `advance_fee`, `fake_customer_care`, `otp_request`, `phishing_link`, `romance_scam`, `family_emergency`, `credit_card_points`, `lottery_prize`, `unknown_contact`) to a human-readable Pattern Library card (title + 1-line "Why this is a scam" + 1-line "What to do").
- Step 3 outputs `matched_pattern_id` + `cited_pattern_title` + `why` + `do_now` in the user's detected language (`te`, `hi`, `ta`, `kn`, `ml`, `bn`, `mr`, `en`, or code-mixed `hinglish`/`tenglish` rendered cleanly).