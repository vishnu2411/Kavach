"""
CLI runner for leak-free, family-grouped Kavach evaluation on CSV splits.

Modes:
  - rules: Deterministic Step 1 + Step 2 only (offline, <1s)
  - live:  Live Gemini Step 1 + Step 2
  - full:  Step 1 + Step 2 + Contrastive Pool RAG + Calibrated Step 3 Judge (concurrent)

Usage:
    python -m eval.run_eval --csv path/to/kavach_uniform.csv --split dev --mode full --out dev_full.json
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import json
from pathlib import Path

from eval.metrics import EvalRowResult, SLICE_COLUMNS, build_full_eval_report
from app.services.check_rules import run_check_rules
from app.services.judge_service import run_judge_step
from app.services.rag_retriever import retrieve_contrastive
from app.services.read_service import _deterministic_extract_signals, run_read_step


def _is_positive_label(raw_label: str) -> bool:
    norm = raw_label.strip().lower()
    return norm in {"scam", "spam", "fraud", "suspicious", "1", "true", "positive"}


async def evaluate_csv(
    csv_path: Path,
    *,
    split: str = "dev",
    mode: str = "rules",
    limit: int | None = None,
    allow_pool: bool = False,
    concurrency: int = 8,
    t_suspicious: float | None = None,
    t_scam: float | None = None,
) -> dict[str, object]:
    """Run leak-free evaluation on a dataset CSV split."""
    if split.strip().lower() == "pool" and not allow_pool:
        raise ValueError(
            "Refusing to evaluate on split='pool' (reserved for Step 3 few-shot/RAG examples). "
            "Use --split dev or --split test (or pass --allow-pool explicitly)."
        )

    selected_rows: list[dict[str, str]] = []
    with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            row_split = (row.get("split") or "").strip().lower()
            if split != "all" and row_split != split.strip().lower():
                continue
            if not (row.get("text") or "").strip():
                continue
            selected_rows.append(row)
            if limit is not None and len(selected_rows) >= limit:
                break

    sem = asyncio.Semaphore(max(1, concurrency))
    completed = 0
    total = len(selected_rows)

    async def _eval_one(row: dict[str, str]) -> tuple[EvalRowResult, dict[str, object]]:
        nonlocal completed
        text = (row.get("text") or "").strip()
        row_split = (row.get("split") or "").strip().lower()
        gt_scam = _is_positive_label(row.get("label") or "")

        async with sem:
            schema_valid = True
            scam_risk_score = 0.0
            matched_pattern_id = "safe_legitimate"
            floor = "SAFE"

            try:
                if mode == "live":
                    read_res, _ = await run_read_step(text=text, modality="text")
                    check_res = run_check_rules(read_res)
                    verdict = check_res.minimum_verdict_floor
                    high_sev = check_res.high_severity_triggered
                    floor = check_res.minimum_verdict_floor
                    scam_risk_score = round(check_res.risk_score / 100.0, 4)
                elif mode == "full":
                    # Dual-path Step 1 + Step 2 + Contrastive Pool RAG + Calibrated Step 3 Judge
                    read_res = _deterministic_extract_signals(text, modality="text")
                    check_res = run_check_rules(read_res)
                    floor = check_res.minimum_verdict_floor
                    rag_ctx = await retrieve_contrastive(text, k_scam=3, k_safe=2, use_embeddings=True)
                    judge_res, _ = await run_judge_step(
                        read_res,
                        check_res,
                        rag_ctx,
                        response_language="en",
                        t_suspicious=t_suspicious,
                        t_scam=t_scam,
                        use_llm=True,
                    )
                    verdict = judge_res.verdict.value
                    high_sev = verdict == "SCAM" or check_res.high_severity_triggered
                    scam_risk_score = judge_res.scam_risk_score
                    matched_pattern_id = judge_res.matched_pattern_id
                else:
                    read_res = _deterministic_extract_signals(text, modality="text")
                    check_res = run_check_rules(read_res)
                    verdict = check_res.minimum_verdict_floor
                    high_sev = check_res.high_severity_triggered
                    floor = check_res.minimum_verdict_floor
                    scam_risk_score = round(check_res.risk_score / 100.0, 4)
            except Exception:
                schema_valid = False
                verdict = "SUSPICIOUS"
                high_sev = False
                scam_risk_score = 0.5

        completed += 1
        if mode in ("full", "live") and (completed % 25 == 0 or completed == total):
            print(f"  Evaluated {completed}/{total} rows ({mode})...")

        slices = {col: (row.get(col) or "").strip() for col in SLICE_COLUMNS}
        eval_row = EvalRowResult(
            row_id=(row.get("id") or "").strip(),
            family=(row.get("family") or "").strip(),
            split=row_split,
            ground_truth_scam=gt_scam,
            predicted_scam_or_suspicious=verdict in ("SCAM", "SUSPICIOUS"),
            predicted_verdict=verdict,
            high_severity_triggered=high_sev,
            schema_valid=schema_valid,
            slices=slices,
        )
        pred_record = {
            "id": eval_row.row_id,
            "family": eval_row.family,
            "ground_truth_scam": gt_scam,
            "verdict": verdict,
            "scam_risk_score": scam_risk_score,
            "minimum_verdict_floor": floor,
            "matched_pattern_id": matched_pattern_id,
            "slices": slices,
        }
        return eval_row, pred_record

    pairs = await asyncio.gather(*[_eval_one(r) for r in selected_rows])
    eval_rows = [p[0] for p in pairs]
    predictions = [p[1] for p in pairs]

    report = build_full_eval_report(eval_rows, split=split)
    report["mode"] = mode
    report["thresholds"] = {"t_suspicious": t_suspicious, "t_scam": t_scam}
    report["predictions"] = predictions
    return report


def _print_summary(report: dict[str, object]) -> None:
    row_m = report["row_metrics"]
    fam_m = report["family_macro_metrics"]
    preds = report.get("predictions") or []
    safe_to_scam = sum(1 for p in preds if not p["ground_truth_scam"] and p["verdict"] == "SCAM")
    safe_total = max(1, int(row_m["safe_count"]))
    print(f"\n=== Kavach Evaluation Report (split={report['split']}, mode={report.get('mode')}) ===")
    print(f"Rows: {row_m['count']} (SCAM={row_m['scam_count']}, SAFE={row_m['safe_count']}) | Families: {fam_m['family_count']}")
    print(f"  Row-level Scam Recall:            {row_m['scam_recall']:.2%} (Missed-Scam FNR={row_m['missed_scam_fnr']:.2%})")
    print(f"  Family-macro Scam Recall:         {fam_m['family_macro_scam_recall']:.2%}")
    print(f"  SAFE -> SCAM False Positive Rate: {safe_to_scam / safe_total:.2%} ({safe_to_scam}/{row_m['safe_count']})")
    print(f"  High-Sev Rule Coverage (SCAM):    {row_m['high_sev_scam_coverage']:.2%} (family-macro: {fam_m['family_macro_high_sev_coverage']:.2%})")
    print(f"  Schema Validity Rate:             {row_m['schema_validity_rate']:.2%}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Kavach family-grouped evaluation runner")
    parser.add_argument("--csv", required=True, type=Path, help="Path to evaluation dataset CSV")
    parser.add_argument("--split", default="dev", help="Dataset split to evaluate (dev or test)")
    parser.add_argument("--mode", choices=("rules", "live", "full"), default="rules")
    parser.add_argument("--limit", type=int, default=None, help="Optional max rows to evaluate")
    parser.add_argument("--concurrency", type=int, default=8, help="Concurrent API calls for full/live mode")
    parser.add_argument("--t-suspicious", type=float, default=None)
    parser.add_argument("--t-scam", type=float, default=None)
    parser.add_argument("--out", type=Path, default=None, help="Optional path to write JSON report")
    parser.add_argument("--allow-pool", action="store_true", help="Override pool leakage guard")
    args = parser.parse_args()

    report = asyncio.run(
        evaluate_csv(
            args.csv,
            split=args.split,
            mode=args.mode,
            limit=args.limit,
            allow_pool=args.allow_pool,
            concurrency=args.concurrency,
            t_suspicious=args.t_suspicious,
            t_scam=args.t_scam,
        )
    )
    _print_summary(report)

    if args.out is not None:
        args.out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"\nSaved full JSON report to {args.out}")


if __name__ == "__main__":
    main()
