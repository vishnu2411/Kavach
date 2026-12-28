"""Unit tests for RAG Phase 3: zero-leakage pool index, contrastive retrieval, and calibrated Judge."""

from app.core.pattern_library import PATTERN_LIBRARY, get_pattern_card, is_valid_pattern_id
from app.schemas.pipeline import JudgeVerdict
from app.services.check_rules import run_check_rules
from app.services.judge_service import apply_calibrated_thresholds, run_judge_step
from app.services.rag_retriever import load_pool_index, retrieve_contrastive
from app.services.read_service import _deterministic_extract_signals


def test_canonical_pattern_library_has_25_plus_entries():
    assert len(PATTERN_LIBRARY) >= 26
    assert is_valid_pattern_id("digital_arrest")
    assert is_valid_pattern_id("electricity_disconnection")
    assert is_valid_pattern_id("safe_legitimate")
    assert get_pattern_card("bank_otp").pattern_id == "safe_legitimate"


def test_pool_index_loads_in_memory():
    idx = load_pool_index()
    assert idx is not None
    assert idx.embeddings.shape[0] == len(idx.items)
    assert idx.embeddings.shape[1] == 768
    assert idx.is_scam.sum() > 0
    assert (~idx.is_scam).sum() > 0


async def test_contrastive_retrieval_returns_scam_and_safe_buckets():
    ctx = await retrieve_contrastive(
        "Your electricity will be disconnected tonight at 9:30 PM. Call 98XXXXXX21 immediately.",
        k_scam=3,
        k_safe=2,
        use_embeddings=False,
    )
    assert len(ctx.top_scam) == 3
    assert len(ctx.top_safe) == 2
    assert all(ex.label != "SAFE" for ex in ctx.top_scam)
    assert all(ex.label == "SAFE" for ex in ctx.top_safe)


def test_calibrated_thresholds_and_floor_enforcement():
    # Threshold mapping
    assert apply_calibrated_thresholds(0.80, "SAFE", t_suspicious=0.30, t_scam=0.65) == JudgeVerdict.SCAM
    assert apply_calibrated_thresholds(0.45, "SAFE", t_suspicious=0.30, t_scam=0.65) == JudgeVerdict.SUSPICIOUS
    assert apply_calibrated_thresholds(0.10, "SAFE", t_suspicious=0.30, t_scam=0.65) == JudgeVerdict.SAFE
    # Floor cannot be downgraded even if risk score is 0.0
    assert apply_calibrated_thresholds(0.05, "SCAM", t_suspicious=0.30, t_scam=0.65) == JudgeVerdict.SCAM
    assert apply_calibrated_thresholds(0.05, "SUSPICIOUS", t_suspicious=0.30, t_scam=0.65) == JudgeVerdict.SUSPICIOUS


async def test_judge_step_always_cites_valid_pattern_id():
    read_res = _deterministic_extract_signals(
        "CBI officer: Digital arrest warrant issued for your Aadhaar parcel. Do not disconnect."
    )
    check_res = run_check_rules(read_res)
    rag_ctx = await retrieve_contrastive(read_res.raw_text, use_embeddings=False)
    judge_res, used_llm = await run_judge_step(read_res, check_res, rag_ctx, use_llm=False)

    assert used_llm is False
    assert judge_res.verdict == JudgeVerdict.SCAM
    assert is_valid_pattern_id(judge_res.matched_pattern_id)
    assert judge_res.matched_pattern_id != "safe_legitimate"
