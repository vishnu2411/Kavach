"""Row-level, family-macro, and sliced evaluation metrics for Kavach Step 1 + Step 2."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field


SLICE_COLUMNS = ("language", "script", "channel", "pattern_id", "source", "review_flag")


@dataclass
class EvalRowResult:
    row_id: str
    family: str
    split: str
    ground_truth_scam: bool
    predicted_scam_or_suspicious: bool
    predicted_verdict: str
    high_severity_triggered: bool
    schema_valid: bool = True
    slices: dict[str, str] = field(default_factory=dict)


def _safe_div(num: float, den: float) -> float:
    return round(num / den, 4) if den > 0 else 0.0


def compute_binary_metrics(rows: list[EvalRowResult]) -> dict[str, float | int]:
    """Compute row-level recall, precision, F1, FNR (missed scam), and SAFE high-sev FP rate."""
    total = len(rows)
    tp = sum(1 for r in rows if r.ground_truth_scam and r.predicted_scam_or_suspicious)
    fn = sum(1 for r in rows if r.ground_truth_scam and not r.predicted_scam_or_suspicious)
    fp = sum(1 for r in rows if not r.ground_truth_scam and r.predicted_scam_or_suspicious)
    tn = sum(1 for r in rows if not r.ground_truth_scam and not r.predicted_scam_or_suspicious)

    scam_rows = tp + fn
    safe_rows = fp + tn

    scam_high_sev = sum(1 for r in rows if r.ground_truth_scam and r.high_severity_triggered)
    safe_high_sev_fp = sum(1 for r in rows if not r.ground_truth_scam and r.high_severity_triggered)
    valid_schema = sum(1 for r in rows if r.schema_valid)

    recall = _safe_div(tp, scam_rows)
    precision = _safe_div(tp, tp + fp)
    f1 = _safe_div(2 * precision * recall, precision + recall)

    return {
        "count": total,
        "scam_count": scam_rows,
        "safe_count": safe_rows,
        "tp": tp,
        "fn": fn,
        "fp": fp,
        "tn": tn,
        "scam_recall": recall,
        "missed_scam_fnr": _safe_div(fn, scam_rows),
        "precision": precision,
        "f1": f1,
        "high_sev_scam_coverage": _safe_div(scam_high_sev, scam_rows),
        "high_sev_safe_fpr": _safe_div(safe_high_sev_fp, safe_rows),
        "schema_validity_rate": _safe_div(valid_schema, total),
    }


def compute_family_macro_metrics(rows: list[EvalRowResult]) -> dict[str, float | int]:
    """
    Group predictions by `family` so high-volume synthetic templates do not mask
    misses on underrepresented regional/handwritten families.
    """
    by_family: dict[str, list[EvalRowResult]] = defaultdict(list)
    for idx, row in enumerate(rows):
        fam = row.family.strip() if row.family and row.family.strip() else f"singleton-{row.row_id or idx}"
        by_family[fam].append(row)

    scam_family_recalls: list[float] = []
    scam_family_high_sev: list[float] = []
    safe_family_fprs: list[float] = []
    safe_family_high_sev_fprs: list[float] = []

    for fam_rows in by_family.values():
        m = compute_binary_metrics(fam_rows)
        if m["scam_count"] > 0:
            scam_family_recalls.append(float(m["scam_recall"]))
            scam_family_high_sev.append(float(m["high_sev_scam_coverage"]))
        if m["safe_count"] > 0:
            safe_family_fprs.append(_safe_div(float(m["fp"]), float(m["safe_count"])))
            safe_family_high_sev_fprs.append(float(m["high_sev_safe_fpr"]))

    return {
        "family_count": len(by_family),
        "scam_family_count": len(scam_family_recalls),
        "safe_family_count": len(safe_family_fprs),
        "family_macro_scam_recall": _safe_div(sum(scam_family_recalls), len(scam_family_recalls)),
        "family_macro_high_sev_coverage": _safe_div(sum(scam_family_high_sev), len(scam_family_high_sev)),
        "family_macro_safe_fpr": _safe_div(sum(safe_family_fprs), len(safe_family_fprs)),
        "family_macro_high_sev_safe_fpr": _safe_div(sum(safe_family_high_sev_fprs), len(safe_family_high_sev_fprs)),
    }


def compute_slice_metrics(
    rows: list[EvalRowResult],
    slice_columns: tuple[str, ...] = SLICE_COLUMNS,
) -> dict[str, dict[str, dict[str, float | int]]]:
    """Compute row-level & family-macro metrics broken down by each slice column."""
    report: dict[str, dict[str, dict[str, float | int]]] = {}
    for col in slice_columns:
        buckets: dict[str, list[EvalRowResult]] = defaultdict(list)
        for row in rows:
            val = (row.slices.get(col) or "").strip() or "(empty)"
            buckets[val].append(row)
        report[col] = {}
        for val, bucket_rows in sorted(buckets.items()):
            row_m = compute_binary_metrics(bucket_rows)
            fam_m = compute_family_macro_metrics(bucket_rows)
            report[col][val] = {
                "count": row_m["count"],
                "families": fam_m["family_count"],
                "scam_recall": row_m["scam_recall"],
                "family_macro_scam_recall": fam_m["family_macro_scam_recall"],
                "high_sev_scam_coverage": row_m["high_sev_scam_coverage"],
                "high_sev_safe_fpr": row_m["high_sev_safe_fpr"],
            }
    return report


def build_full_eval_report(rows: list[EvalRowResult], split: str) -> dict[str, object]:
    return {
        "split": split,
        "row_metrics": compute_binary_metrics(rows),
        "family_macro_metrics": compute_family_macro_metrics(rows),
        "slices": compute_slice_metrics(rows),
    }
