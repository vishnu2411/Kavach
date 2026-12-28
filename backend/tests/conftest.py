"""Pytest configuration: keep unit & eval tests fast/deterministic unless KAVACH_RUN_LIVE_TESTS=1."""

import os
import pytest

from app.config import get_settings


@pytest.fixture(autouse=True)
def _isolate_unit_tests(monkeypatch):
    if os.environ.get("KAVACH_RUN_LIVE_TESTS") == "1":
        get_settings.cache_clear()
        yield
        return

    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("GOOGLE_GENAI_USE_ENTERPRISE", "false")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
