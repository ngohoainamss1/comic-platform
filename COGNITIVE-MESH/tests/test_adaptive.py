"""Unit tests for Phase 4 adaptive intelligence components."""
from __future__ import annotations

import pytest
from core.adaptive import AdaptiveContext, StrategySelector, DynamicAgentFactory, DisagreementTrigger
from core.agent_factory import AgentFactory
from core.meta_brain import ComplexityLevel, ReasoningStrategy


def test_strategy_selector() -> None:
    selector = StrategySelector()
    
    ctx_quick = AdaptiveContext(task_id="1", request="test", complexity=ComplexityLevel.QUICK)
    assert selector.select_strategy(ctx_quick) == ReasoningStrategy.DIRECT

    ctx_deep = AdaptiveContext(task_id="2", request="test", complexity=ComplexityLevel.DEEP)
    assert selector.select_strategy(ctx_deep) == ReasoningStrategy.TREE_OF_THOUGHT

    ctx_disagreement = AdaptiveContext(task_id="3", request="test", complexity=ComplexityLevel.NORMAL, disagreement_detected=True)
    assert selector.select_strategy(ctx_disagreement) == ReasoningStrategy.DEBATE


def test_dynamic_agent_factory() -> None:
    base_factory = AgentFactory()
    dynamic = DynamicAgentFactory(base_factory)
    instance = dynamic.spawn_specialist("Cryptographer", "Blockchain Security")
    
    assert instance.config.agent_id == "dynamic_cryptographer_blockchain_security"
    assert "Cryptographer" in instance.config.name
    assert base_factory.get_config(instance.config.agent_id) is not None


def test_disagreement_trigger() -> None:
    trigger = DisagreementTrigger(threshold=0.3)
    
    # High similarity -> no trigger
    similar = ["The answer is 42.", "The correct answer is 42."]
    assert not trigger.evaluate_variance(similar)

    # Low similarity (high disagreement) -> trigger
    diverse = ["Quantum computing uses qubits.", "The recipe for apple pie requires apples and flour."]
    assert trigger.evaluate_variance(diverse)
