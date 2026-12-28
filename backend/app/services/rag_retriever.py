"""In-memory contrastive RAG retriever backed by zero-leakage `artifacts/pool_index.npz`."""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

import numpy as np
from google import genai
from google.genai import types

from app.config import get_settings
from app.schemas.pipeline import RagContext, RagExample

_ARTIFACTS_DIR = Path(__file__).resolve().parent.parent.parent / "artifacts"
_TOKEN_RE = re.compile(r"[a-zA-Z0-9\u0900-\u0D7F]+")


class PoolIndex:
    """Read-only in-memory NumPy vector store for `split == 'pool'` examples."""

    def __init__(self, embeddings: np.ndarray, is_scam: np.ndarray, items: list[dict[str, str]], dim: int) -> None:
        self.embeddings = embeddings  # shape (N, dim), L2-normalized float32
        self.is_scam = is_scam        # shape (N,), bool
        self.items = items
        self.dim = dim
        self._token_sets: list[set[str]] = [
            set(_TOKEN_RE.findall(it.get("text", "").lower())) for it in items
        ]

    def search_by_vector(
        self,
        query_vec: np.ndarray,
        *,
        k_scam: int = 3,
        k_safe: int = 2,
    ) -> RagContext:
        sims = self.embeddings @ query_vec  # cosine similarity in <2ms

        scam_indices = np.flatnonzero(self.is_scam)
        safe_indices = np.flatnonzero(~self.is_scam)

        top_scam_idx = scam_indices[np.argsort(sims[scam_indices])[::-1][:k_scam]] if len(scam_indices) else []
        top_safe_idx = safe_indices[np.argsort(sims[safe_indices])[::-1][:k_safe]] if len(safe_indices) else []

        return RagContext(
            top_scam=[self._to_example(int(i), float(sims[i])) for i in top_scam_idx],
            top_safe=[self._to_example(int(i), float(sims[i])) for i in top_safe_idx],
            retrieval_mode="embedding",
        )

    def search_lexical_fallback(
        self,
        query_text: str,
        *,
        k_scam: int = 3,
        k_safe: int = 2,
    ) -> RagContext:
        q_tokens = set(_TOKEN_RE.findall(query_text.lower()))
        if not q_tokens:
            return RagContext(top_scam=[], top_safe=[], retrieval_mode="lexical_fallback")

        scam_scored: list[tuple[float, int]] = []
        safe_scored: list[tuple[float, int]] = []

        for idx, doc_tokens in enumerate(self._token_sets):
            if not doc_tokens:
                continue
            inter = len(q_tokens.intersection(doc_tokens))
            if inter == 0:
                continue
            union = len(q_tokens.union(doc_tokens))
            score = inter / union
            if self.is_scam[idx]:
                scam_scored.append((score, idx))
            else:
                safe_scored.append((score, idx))

        scam_scored.sort(key=lambda x: x[0], reverse=True)
        safe_scored.sort(key=lambda x: x[0], reverse=True)

        return RagContext(
            top_scam=[self._to_example(i, s) for s, i in scam_scored[:k_scam]],
            top_safe=[self._to_example(i, s) for s, i in safe_scored[:k_safe]],
            retrieval_mode="lexical_fallback",
        )

    def _to_example(self, idx: int, sim: float) -> RagExample:
        it = self.items[idx]
        clamped = max(-1.0, min(1.0, round(sim, 4)))
        return RagExample(
            id=it.get("id", ""),
            label=it.get("label", ""),
            pattern_id=it.get("pattern_id", "other_scam"),
            language=it.get("language", ""),
            script=it.get("script", ""),
            channel=it.get("channel", ""),
            text=it.get("text", "")[:320],
            similarity=clamped,
        )


@lru_cache(maxsize=1)
def load_pool_index() -> PoolIndex | None:
    """Load `artifacts/pool_index.npz` + `pool_meta.json` once into RAM at startup."""
    npz_path = _ARTIFACTS_DIR / "pool_index.npz"
    meta_path = _ARTIFACTS_DIR / "pool_meta.json"
    if not npz_path.exists() or not meta_path.exists():
        return None
    data = np.load(npz_path)
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    return PoolIndex(
        embeddings=data["embeddings"].astype(np.float32),
        is_scam=data["is_scam"].astype(np.bool_),
        items=meta.get("items", []),
        dim=int(meta.get("embedding_dim", 768)),
    )


async def retrieve_contrastive(
    query_text: str,
    *,
    k_scam: int = 3,
    k_safe: int = 2,
    use_embeddings: bool = True,
) -> RagContext:
    """Retrieve top-k SCAM and top-k SAFE neighbors from `pool` strictly in memory."""
    index = load_pool_index()
    if index is None or not query_text.strip():
        return RagContext(top_scam=[], top_safe=[], retrieval_mode="lexical_fallback")

    settings = get_settings()
    has_key = bool(
        settings.gemini_api_key
        and settings.gemini_api_key != "your_google_ai_studio_api_key_here"
    )
    if not use_embeddings or (not has_key and not settings.google_genai_use_enterprise):
        return index.search_lexical_fallback(query_text, k_scam=k_scam, k_safe=k_safe)

    try:
        client = (
            genai.Client(vertexai=True)
            if settings.google_genai_use_enterprise
            else genai.Client(api_key=settings.gemini_api_key)
        )
        res = await client.aio.models.embed_content(
            model=settings.kavach_embedding_model,
            contents=query_text.strip()[:2000],
            config=types.EmbedContentConfig(
                task_type="RETRIEVAL_QUERY",
                output_dimensionality=index.dim,
            ),
        )
        vec = np.asarray(res.embeddings[0].values, dtype=np.float32)
        norm = float(np.linalg.norm(vec))
        if norm > 0:
            vec = vec / norm
        return index.search_by_vector(vec, k_scam=k_scam, k_safe=k_safe)
    except Exception:
        return index.search_lexical_fallback(query_text, k_scam=k_scam, k_safe=k_safe)
