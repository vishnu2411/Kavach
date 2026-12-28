"""Unit tests for Upgrade Phase 4: family-grouped evaluation metrics, slices, and pool leakage guard."""

import csv
from pathlib import Path
import pytest

from eval.run_eval import evaluate_csv


def _write_sample_csv(path: Path) -> None:
    fieldnames = [
        "id", "text", "language", "script", "channel", "label",
        "pattern_id", "source", "source_category", "is_synthetic",
        "family", "review_flag", "split",
    ]
    rows = [
        # 3 rows in one high-volume English template family (all caught)
        {
            "id": "r1", "text": "Your electricity will be disconnected tonight at 9:30 PM. Call officer 98XXXXXX21 immediately.",
            "language": "en", "script": "latin", "channel": "sms", "label": "SCAM",
            "pattern_id": "electricity_disconnection", "source": "sentinel", "source_category": "synth",
            "is_synthetic": "true", "family": "fam-elec-1", "review_flag": "", "split": "dev",
        },
        {
            "id": "r2", "text": "Power will be disconnected tonight at 9:30 PM. Call officer 98XXXXXX22 immediately.",
            "language": "en", "script": "latin", "channel": "sms", "label": "SCAM",
            "pattern_id": "electricity_disconnection", "source": "sentinel", "source_category": "synth",
            "is_synthetic": "true", "family": "fam-elec-1", "review_flag": "", "split": "dev",
        },
        # 1 regional Bengali handwritten family (caught)
        {
            "id": "r3", "text": "অভিনন্দন! আপনি ₹২৫ লক্ষ জিতেছেন। ₹৫০০ প্রসেসিং ফি দিন।",
            "language": "bn", "script": "bengali", "channel": "sms_or_whatsapp", "label": "SCAM",
            "pattern_id": "lottery_prize", "source": "seed_handwritten", "source_category": "seed",
            "is_synthetic": "false", "family": "fam-bn-1", "review_flag": "", "split": "dev",
        },
        # 1 genuine SAFE bank OTP
        {
            "id": "r4", "text": "Your SBI OTP is 482910 valid for 5 minutes. Bank staff will never ask for OTP. Do not share.",
            "language": "en", "script": "latin", "channel": "sms", "label": "SAFE",
            "pattern_id": "bank_otp", "source": "seed_handwritten", "source_category": "seed",
            "is_synthetic": "false", "family": "fam-safe-otp", "review_flag": "", "split": "dev",
        },
        # 1 pool row (must be excluded when split='dev')
        {
            "id": "p1", "text": "Pool example only",
            "language": "en", "script": "latin", "channel": "sms", "label": "SCAM",
            "pattern_id": "phishing_link", "source": "pool", "source_category": "pool",
            "is_synthetic": "false", "family": "fam-pool", "review_flag": "", "split": "pool",
        },
    ]
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


async def test_eval_cli_blocks_pool_leakage(tmp_path: Path):
    csv_file = tmp_path / "dataset.csv"
    _write_sample_csv(csv_file)
    with pytest.raises(ValueError, match="pool"):
        await evaluate_csv(csv_file, split="pool", mode="rules")


async def test_eval_cli_row_family_and_slice_metrics(tmp_path: Path):
    csv_file = tmp_path / "dataset.csv"
    _write_sample_csv(csv_file)

    report = await evaluate_csv(csv_file, split="dev", mode="rules")
    row_m = report["row_metrics"]
    fam_m = report["family_macro_metrics"]
    slices = report["slices"]

    assert row_m["count"] == 4
    assert row_m["scam_recall"] == 1.0
    assert row_m["high_sev_safe_fpr"] == 0.0
    assert fam_m["family_count"] == 3  # fam-elec-1 (2 rows), fam-bn-1 (1 row), fam-safe-otp (1 row)
    assert fam_m["family_macro_scam_recall"] == 1.0
    assert "bn" in slices["language"]
    assert "electricity_disconnection" in slices["pattern_id"]
