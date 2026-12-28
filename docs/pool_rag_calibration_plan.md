# Task 2 Plan: `pool`-Split Pattern RAG & Step 3 Calibration

## 1. Deliverables
1. `app/core/pattern_library.py` — Canonical metadata dictionary for all 25+ `pattern_id` values.
2. `scripts/build_pool_index.py` — Offline builder reading `split == "pool"`, deduplicating by `(family, pattern_id)`, embedding via `gemini-embedding-001` (or `gemini-embedding-2` for multimodal readiness), and saving static read-only `artifacts/pool_index.npz` + `artifacts/pool_meta.json`.
3. `app/services/rag_retriever.py` — Startup in-memory loader returning contrastive `(top_scam, top_safe)` neighbors via cosine similarity.
4. `app/services/judge_service.py` — Step 3 Gemini structured verdict (`JudgeResult`) consuming `(ReadResult, CheckResult, rag_context)` + calibrated thresholds.
5. `eval/calibrate_thresholds.py` — Grid-search script on `dev` to pick `(t_suspicious, t_scam)` minimizing missed scams.

## 2. File & Schema Design

### `JudgeResult` (`app/schemas/pipeline.py` extension)
- `verdict`: `Enum("SCAM", "SUSPICIOUS", "SAFE")`
- `confidence`: `float` (`0.0–1.0`)
- `scam_risk_score`: `float` (`0.0–1.0`)
- `matched_pattern_id`: `str` (from canonical pattern library or `"safe_legitimate"`)
- `cited_pattern_name`: `str`
- `reason_english`: `str`
- `reason_user_language`: `str` (natural explanation in `ReadResult.detected_language`)
- `action_steps_user_language`: `List[str]` (2–3 concrete actions)

## 3. Execution Steps
- [ ] **Step 1:** Curate `pattern_library.py` with descriptions and safe-counterpart distinctions for every `pattern_id` in the CSV.
- [ ] **Step 2:** Run `build_pool_index.py` strictly on `split == "pool"` (assert zero overlap with `dev`/`test` `family` IDs).
- [ ] **Step 3:** Implement `rag_retriever.py` returning top-3 `SCAM`/`SUSPICIOUS` and top-2 `SAFE` examples using `ReadResult.english_gist`.
- [ ] **Step 4:** Build `judge_service.py` enforcing `CheckResult.minimum_verdict_floor` and structured JSON output.
- [ ] **Step 5:** Run `eval/run_eval.py --split dev --mode full` and `calibrate_thresholds.py` to tune `(t_suspicious, t_scam)` for >= 98% `SCAM` recall.
- [ ] **Step 6:** Run a single locked validation on `split == "test"` and record metrics per `(language, script, channel, pattern_id)`.

## 4. Definition of Done
- `artifacts/pool_index.npz` contains zero `dev` or `test` `family` IDs (verified by automated assertion).
- `JudgeResult` always cites a valid `pattern_id` on `SCAM`/`SUSPICIOUS` verdicts.
- Missed-scam rate (`SCAM -> SAFE`) on `test` is **< 2%** across both English and regional `seed_handwritten` subsets.