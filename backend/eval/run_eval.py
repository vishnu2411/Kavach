"""
CLI runner for leak-free, family-grouped Kavach Step 1 + Step 2 evaluation on CSV splits.

Usage:
    python -m eval.run_eval --csv path/to/dataset.csv --split dev --mode rules
    python -m eval.run_eval --csv path/to/dataset.csv --split dev --mode live --limit 50 --out dev_report.json
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import json
from pathlib import Path

from eval.metrics import EvalRowResult, SLICE_COLUMNS, build_full_eval_report
from app.services.check_rules import run_check_rules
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
) -> dict[str, object]:
    """Run Step 1 + Step 2 evaluation on a dataset CSV split without pool leakage."""
    if split.strip().lower() == "pool" and not allow_pool:
        raise ValueError(
            "Refusing to evaluate on split='pool' (reserved for Step 3 few-shot/RAG examples). "
            "Use --split dev or --split test (or pass --allow-pool explicitly)."
        )

    results: list[EvalRowResult] = []
    with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            row_split = (row.get("split") or "").strip().lower()
            if split != "all" and row_split != split.strip().lower():
                continue

            text = (row.get("text") or "").strip()
            if not text:
                continue

            schema_valid = True
            try:
                if mode == "live":
                    read_res, _ = await run_read_step(text=text, modality="text")
                else:
                    read_res = _deterministic_extract_signals(text, modality="text")
                check_res = run_check_rules(read_res)
                verdict = check_res.minimum_verdict_floor
                high_sev = check_res.high_severity_triggered
            except Exception:
                schema_valid = False
                verdict = "SUSPICIOUS"
                high_sev = False

            results.append(
                EvalRowResult(
                    row_id=(row.get("id") or "").strip(),
                    family=(row.get("family") or "").strip(),
                    split=row_split,
                    ground_truth_scam=_is_positive_label(row.get("label") or ""),
                    predicted_scam_or_suspicious=verdict in ("SCAM", "SUSPICIOUS"),
                    predicted_verdict=verdict,
                    high_severity_triggered=high_sev,
                    schema_valid=schema_valid,
                    slices={col: (row.get(col) or "").strip() for col in SLICE_COLUMNS},
                )
            )

            if limit is not None and len(results) >= limit:
                break

    return build_full_eval_report(results, split=split)


def _print_summary(report: dict[str, object]) -> None:
    row_m = report["row_metrics"]
    fam_m = report["family_macro_metrics"]
    print(f"\n=== Kavach Step 1+2 Evaluation Report (split={report['split']}) ===")
    print(f"Rows: {row_m['count']} (SCAM={row_m['scam_count']}, SAFE={row_m['safe_count']}) | Families: {fam_m['family_count']}")
    print(f"  Row-level Scam Recall:            {row_m['scam_recall']:.2%} (FNR={row_m['missed_scam_fnr']:.2%})")
    print(f"  Family-macro Scam Recall:         {fam_m['family_macro_scam_recall']:.2%}")
    print(f"  High-Sev Rule Coverage (SCAM):    {row_m['high_sev_scam_coverage']:.2%} (family-macro: {fam_m['family_macro_high_sev_coverage']:.2%})")
    print(f"  High-Sev False-Trigger (SAFE):    {row_m['high_sev_safe_fpr']:.2%} (family-macro: {fam_m['family_macro_high_sev_safe_fpr']:.2%})")
    print(f"  Schema Validity Rate:             {row_m['schema_validity_rate']:.2%}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Kavach family-grouped Step 1+2 evaluation runner")
    parser.add_argument("--csv", required=True, type=Path, help="Path to evaluation dataset CSV")
    parser.add_argument("--split", default="dev", help="Dataset split to evaluate (dev or test)")
    parser.add_argument("--mode", choices=("rules", "live"), default="rules", help="Deterministic rules or live Gemini Step 1")
    parser.add_argument("--limit", type=int, default=None, help="Optional max rows to evaluate")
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
        )
    )
    _print_summary(report)

    if args.out is not None:
        args.out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"\nSaved full JSON report to {args.out}")


if __name__ == "__main__":
    main()
