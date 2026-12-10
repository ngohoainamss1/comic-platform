"""
Unit tests for MCTS Inference-Time Verification Tree and AST Mutation Engine.
"""

from __future__ import annotations

import pytest
from core.mcts_evolution_engine import MCTSEvolutionEngine


def test_ast_validation() -> None:
    engine = MCTSEvolutionEngine()
    valid_code = "def add(a, b):\n    return a + b\n"
    invalid_code = "def add(a, b)\n    return a + b\n"

    valid, _ = engine.validate_ast(valid_code)
    assert valid

    invalid, err = engine.validate_ast(invalid_code)
    assert not invalid
    assert err is not None
