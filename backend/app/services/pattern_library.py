"""In-memory loader and matcher for the curated RBI BE(A)WARE Scam Pattern Library."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from app.models.schemas import ScamPattern

_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "rbi_scam_patterns.json"


@lru_cache(maxsize=1)
def load_scam_patterns() -> list[ScamPattern]:
    """Load the curated scam pattern library once into memory."""
    raw = json.loads(_DATA_PATH.read_text(encoding="utf-8"))
    return [ScamPattern.model_validate(item) for item in raw]


def search_patterns(
    tags: list[str] | None = None,
    query_text: str = "",
    limit: int = 5,
) -> list[ScamPattern]:
    """Return top candidate Indian scam patterns matching tags and/or text keywords."""
    patterns = load_scam_patterns()
    normalized_tags = {t.lower().strip() for t in (tags or []) if t.strip()}
    lowered_text = query_text.lower()

    scored: list[tuple[int, ScamPattern]] = []
    for pattern in patterns:
        score = 0
        pattern_tags = {t.lower() for t in pattern.tags}
        tag_overlap = normalized_tags.intersection(pattern_tags)
        score += len(tag_overlap) * 10

        for kw in pattern.keywords:
            if kw.lower() in lowered_text:
                score += 6

        if score > 0:
            scored.append((score, pattern))

    scored.sort(key=lambda item: item[0], reverse=True)
    return [p for _, p in scored[:limit]]
