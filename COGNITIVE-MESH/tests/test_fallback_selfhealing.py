"""
Unit tests for Fallback Router and Self-Healing Engine.
"""

from __future__ import annotations

import pytest
from providers.fallback_router import FallbackRouter
from core.self_healing import SelfHealingEngine


def test_fallback_router_initialization() -> None:
    router = FallbackRouter(primary_model="gemini-3.5-flash-lite")
    assert "gemini-3.5-flash-lite" in router.all_models
    assert len(router.fallback_models) > 0


def test_self_healing_engine() -> None:
    engine = SelfHealingEngine()
    try:
        raise ValueError("Simulated runtime error")
    except Exception as e:
        diagnosis = engine.handle_exception(e)
        assert "ValueError" in diagnosis
        assert "Self-healing diagnostic" in diagnosis
