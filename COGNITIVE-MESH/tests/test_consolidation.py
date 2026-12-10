"""
Unit tests for Episodic Memory Consolidation Engine.
"""

from __future__ import annotations

import pytest
from memory.consolidation import MemoryConsolidator


def test_memory_consolidation() -> None:
    consolidator = MemoryConsolidator(importance_threshold=0.6)
    consolidator.record_event("e1", "Routine API call", importance=0.2)
    consolidator.record_event("e2", "Critical system failure avoided via circuit breaker", importance=0.9)
    consolidator.record_event("e3", "Successful multi-agent consensus achieved", importance=0.8)

    reflections = consolidator.consolidate()
    assert len(reflections) == 1
    assert "Critical system failure" in reflections[0]
    assert "multi-agent consensus" in reflections[0]
