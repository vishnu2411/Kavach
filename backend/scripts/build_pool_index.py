"""
Offline zero-leakage `pool`-split embedding index builder for Kavach Step 3 RAG.

Strictly indexes rows where `split == "pool"`, asserts ZERO overlap with `dev` or `test`
`family` IDs, deduplicates to <= 2 canonical representatives per `(family, pattern_id)`
while keeping all unique `seed_handwritten` rows, and embeds with `gemini-embedding-001` (768-dim).

Usage:
    python -m scripts.build_pool_index --csv "c:/Users/VISHNU/Downloads/kavach_uniform.csv"
"""

from __future__ import annotations

import argparse
import csv
import json
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
from google import genai
from google.genai import types

from app.config import get_settings

DEFAULT_OUT_DIR = Path(__file__).resolve().parent.parent / "artifacts"


def _is_scam_label(label: str) -> bool:
    return label.strip().lower() in {"scam", "spam", "fraud", "suspicious", "1", "true"}


def select_pool_representatives(
    csv_path: Path,
    max_per_family: int = 2,
) -> tuple[list[dict[str, str]], dict[str, int]]:
    """
    Load `split == "pool"` rows, assert zero family overlap with `dev`/`test`,
    and deduplicate by `(family, pattern_id)` keeping all unique `seed_handwritten` rows.
    """
    pool_rows: list[dict[str, str]] = []
    dev_families: set[str] = set()
    test_families: set[str] = set()

    with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            split = (row.get("split") or "").strip().lower()
            fam = (row.get("family") or "").strip()
            if split == "dev" and fam:
                dev_families.add(fam)
            elif split == "test" and fam:
                test_families.add(fam)
            elif split == "pool":
                pool_rows.append(row)

    pool_families = {(r.get("family") or "").strip() for r in pool_rows if (r.get("family") or "").strip()}
    leak_dev = pool_families.intersection(dev_families)
    leak_test = pool_families.intersection(test_families)
    assert not leak_dev, f"LEAKAGE DETECTED: pool shares {len(leak_dev)} family IDs with dev: {list(leak_dev)[:5]}"
    assert not leak_test, f"LEAKAGE DETECTED: pool shares {len(leak_test)} family IDs with test: {list(leak_test)[:5]}"

    selected: list[dict[str, str]] = []
    counts: dict[tuple[str, str], int] = defaultdict(int)
    seen_texts: set[str] = set()

    for row in pool_rows:
        text = (row.get("text") or "").strip()
        if not text:
            continue
        norm_text = " ".join(text.lower().split())
        if norm_text in seen_texts:
            continue

        fam = (row.get("family") or "").strip() or (row.get("id") or "").strip()
        pat = (row.get("pattern_id") or "").strip()
        source = (row.get("source") or "").strip().lower()

        # Keep ALL unique seed_handwritten rows; cap templated families to max_per_family
        if source != "seed_handwritten" and counts[(fam, pat)] >= max_per_family:
            continue

        seen_texts.add(norm_text)
        counts[(fam, pat)] += 1
        selected.append({
            "id": (row.get("id") or "").strip(),
            "text": text,
            "english_gist": text[:400],
            "label": (row.get("label") or "").strip().upper(),
            "pattern_id": pat or ("safe_legitimate" if not _is_scam_label(row.get("label") or "") else "other_scam"),
            "language": (row.get("language") or "").strip(),
            "script": (row.get("script") or "").strip(),
            "channel": (row.get("channel") or "").strip(),
            "family": fam,
            "source": source,
        })

    stats = {
        "total_pool_rows": len(pool_rows),
        "indexed_rows": len(selected),
        "scam_indexed": sum(1 for r in selected if _is_scam_label(r["label"])),
        "safe_indexed": sum(1 for r in selected if not _is_scam_label(r["label"])),
        "dev_families_checked": len(dev_families),
        "test_families_checked": len(test_families),
    }
    return selected, stats


def embed_texts(
    texts: list[str],
    *,
    model: str = "gemini-embedding-001",
    dim: int = 768,
    batch_size: int = 64,
) -> np.ndarray:
    """Embed texts via Google GenAI SDK and L2-normalize to float32 (N, dim)."""
    settings = get_settings()
    if not settings.gemini_api_key and not settings.google_genai_use_enterprise:
        raise RuntimeError("GEMINI_API_KEY is required to build the pool embedding index.")

    client = (
        genai.Client(vertexai=True)
        if settings.google_genai_use_enterprise
        else genai.Client(api_key=settings.gemini_api_key)
    )

    all_vecs: list[list[float]] = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        res = None
        for attempt in range(1, 5):
            try:
                res = client.models.embed_content(
                    model=model,
                    contents=batch,
                    config=types.EmbedContentConfig(
                        task_type="RETRIEVAL_DOCUMENT",
                        output_dimensionality=dim,
                    ),
                )
                break
            except Exception as exc:
                if attempt == 4:
                    raise
                print(f"  Batch {i} attempt {attempt} failed ({type(exc).__name__}), retrying in {attempt * 2}s...")
                time.sleep(attempt * 2)
        for emb in (res.embeddings if res else None) or []:
            all_vecs.append(list(emb.values))
        print(f"  Embedded {min(i + batch_size, len(texts))}/{len(texts)} pool examples...")

    mat = np.asarray(all_vecs, dtype=np.float32)
    norms = np.linalg.norm(mat, axis=1, keepdims=True)
    norms = np.where(norms == 0, 1.0, norms)
    return mat / norms


def build_index(
    csv_path: Path,
    out_dir: Path = DEFAULT_OUT_DIR,
    model: str = "gemini-embedding-001",
    dim: int = 768,
    max_per_family: int = 2,
) -> dict[str, int]:
    selected, stats = select_pool_representatives(csv_path, max_per_family=max_per_family)
    print(f"Zero-leakage check PASSED (0 overlap with {stats['dev_families_checked']} dev & {stats['test_families_checked']} test families).")
    print(f"Selected {stats['indexed_rows']}/{stats['total_pool_rows']} deduplicated pool rows (SCAM={stats['scam_indexed']}, SAFE={stats['safe_indexed']}).")

    texts = [
        f"[{r['label']} | {r['pattern_id']} | {r['language']}] {r['text']}"
        for r in selected
    ]
    embeddings = embed_texts(texts, model=model, dim=dim)
    is_scam = np.asarray([_is_scam_label(r["label"]) for r in selected], dtype=np.bool_)

    out_dir.mkdir(parents=True, exist_ok=True)
    npz_path = out_dir / "pool_index.npz"
    meta_path = out_dir / "pool_meta.json"

    np.savez_compressed(npz_path, embeddings=embeddings, is_scam=is_scam)
    meta_payload = {
        "embedding_model": model,
        "embedding_dim": dim,
        "stats": stats,
        "items": selected,
    }
    meta_path.write_text(json.dumps(meta_payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved {npz_path} ({npz_path.stat().st_size / 1024:.1f} KB) and {meta_path}.")
    return stats


def main() -> None:
    parser = argparse.ArgumentParser(description="Build zero-leakage pool RAG index for Kavach")
    parser.add_argument("--csv", required=True, type=Path, help="Path to kavach_uniform.csv")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--model", default="gemini-embedding-001")
    parser.add_argument("--dim", type=int, default=768)
    parser.add_argument("--max-per-family", type=int, default=2)
    args = parser.parse_args()

    build_index(
        args.csv,
        out_dir=args.out_dir,
        model=args.model,
        dim=args.dim,
        max_per_family=args.max_per_family,
    )


if __name__ == "__main__":
    main()
