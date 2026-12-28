"""
Asymmetric threshold calibration script on `dev` predictions.

Grid-searches `(t_suspicious, t_scam)` to maximize Family-Macro SCAM Recall (minimizing missed scams)
while capping `SAFE -> SCAM` false positives.

Usage:
    python -m eval.calibrate_thresholds --report dev_full_report.json
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from eval.metrics import EvalRowResult, compute_binary_metrics, compute_family_macro_metrics
from app.services.judge_service import apply_calibrated_thresholds


def calibrate_on_predictions(
    predictions: list[dict[str, object]],
    *,
    max_safe_to_scam_fpr: float = 0.05,
) -> dict[str, object]:
    """Grid-search `(t_suspicious, t_scam)` on dev predictions."""
    t_susp_grid = [round(0.10 + 0.05 * i, 2) for i in range(10)]  # 0.10 .. 0.55
    t_scam_grid = [round(0.45 + 0.05 * i, 2) for i in range(10)]  # 0.45 .. 0.90

    candidates: list[dict[str, object]] = []
    for ts in t_susp_grid:
        for tc in t_scam_grid:
            if ts >= tc:
                continue
            eval_rows: list[EvalRowResult] = []
            safe_to_scam = 0
            safe_count = 0

            for p in predictions:
                gt = bool(p["ground_truth_scam"])
                score = float(p["scam_risk_score"])
                floor = str(p.get("minimum_verdict_floor") or "SAFE")
                verdict = apply_calibrated_thresholds(score, floor, t_suspicious=ts, t_scam=tc).value
                if not gt:
                    safe_count += 1
                    if verdict == "SCAM":
                        safe_to_scam += 1
                eval_rows.append(
                    EvalRowResult(
                        row_id=str(p.get("id") or ""),
                        family=str(p.get("family") or ""),
                        split="dev",
                        ground_truth_scam=gt,
                        predicted_scam_or_suspicious=verdict in ("SCAM", "SUSPICIOUS"),
                        predicted_verdict=verdict,
                        high_severity_triggered=(verdict == "SCAM"),
                        slices=dict(p.get("slices") or {}),
                    )
                )

            row_m = compute_binary_metrics(eval_rows)
            fam_m = compute_family_macro_metrics(eval_rows)
            safe_scam_fpr = safe_to_scam / safe_count if safe_count else 0.0

            candidates.append({
                "t_suspicious": ts,
                "t_scam": tc,
                "row_scam_recall": row_m["scam_recall"],
                "family_macro_scam_recall": fam_m["family_macro_scam_recall"],
                "missed_scam_fnr": row_m["missed_scam_fnr"],
                "safe_to_scam_fpr": round(safe_scam_fpr, 4),
                "safe_any_alert_fpr": round(float(row_m["fp"]) / safe_count, 4) if safe_count else 0.0,
                "f1": row_m["f1"],
            })

    feasible = [c for c in candidates if float(c["safe_to_scam_fpr"]) <= max_safe_to_scam_fpr]
    pool = feasible if feasible else candidates

    # Primary objective: maximize family_macro_scam_recall, then row_scam_recall, then minimize safe_to_scam_fpr & safe_any_alert_fpr, then maximize F1
    best = max(
        pool,
        key=lambda c: (
            float(c["family_macro_scam_recall"]),
            float(c["row_scam_recall"]),
            -float(c["safe_to_scam_fpr"]),
            -float(c["safe_any_alert_fpr"]),
            float(c["f1"]),
        ),
    )

    return {
        "best": best,
        "evaluated_pairs": len(candidates),
        "feasible_pairs": len(feasible),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Calibrate asymmetric thresholds on dev report")
    parser.add_argument("--report", required=True, type=Path, help="Path to dev_full_report.json")
    parser.add_argument("--max-safe-to-scam-fpr", type=float, default=0.05)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()

    data = json.loads(args.report.read_text(encoding="utf-8"))
    if str(data.get("split", "")).lower() != "dev":
        raise ValueError(f"Calibration MUST run only on split='dev' (got split={data.get('split')!r}).")

    result = calibrate_on_predictions(
        data.get("predictions") or [],
        max_safe_to_scam_fpr=args.max_safe_to_scam_fpr,
    )
    best = result["best"]
    print("\n=== Optimal Calibrated Thresholds (dev) ===")
    print(f"  t_suspicious = {best['t_suspicious']}, t_scam = {best['t_scam']}")
    print(f"  Row Scam Recall:          {best['row_scam_recall']:.2%} (FNR={best['missed_scam_fnr']:.2%})")
    print(f"  Family-Macro Scam Recall: {best['family_macro_scam_recall']:.2%}")
    print(f"  SAFE -> SCAM FPR:         {best['safe_to_scam_fpr']:.2%}")
    print(f"  SAFE -> Any Alert FPR:    {best['safe_any_alert_fpr']:.2%}")
    print(f"  F1:                       {best['f1']:.4f}")

    if args.out is not None:
        args.out.write_text(json.dumps(result, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
