"""
Unit tests for Semantic Cache and Output Guardrails.
"""

from __future__ import annotations

import pytest
import asyncio
from memory.semantic_cache import SemanticCache
from core.guardrails import OutputGuardrail


@pytest.mark.asyncio
async def test_semantic_cache() -> None:
    cache = SemanticCache(db_path="data/test_cache.db", ttl_seconds=60)
    await cache.initialize()
    await cache.clear()

    query = "What is quantum computing?"
    resp = {"content": "Quantum computing uses qubits.", "tokens": 50}

    assert await cache.get(query) is None
    await cache.set(query, resp)

    cached = await cache.get(query)
    assert cached is not None
    assert cached["content"] == "Quantum computing uses qubits."
    await cache.clear()


def test_output_guardrail() -> None:
    valid_text = 'Here is the result: {"confidence": 0.95, "status": "pass"}'
    is_valid, parsed = OutputGuardrail.validate_json_structure(valid_text)
    assert is_valid
    assert isinstance(parsed, dict)
    assert parsed["confidence"] == 0.95

    invalid_text = "Plain text response without JSON"
    is_valid_inv, _ = OutputGuardrail.validate_json_structure(invalid_text)
    assert not is_valid_inv
