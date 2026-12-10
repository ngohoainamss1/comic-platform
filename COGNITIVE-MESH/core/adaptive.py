"""Adaptive intelligence subsystem for dynamic agent generation, complexity routing, and strategy selection."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from core.agent_factory import AgentConfig, AgentFactory, AgentInstance
from core.meta_brain import ComplexityLevel, ReasoningStrategy, TaskPlan, AgentAssignment


@dataclass
class AdaptiveContext:
    task_id: str
    request: str
    complexity: ComplexityLevel
    disagreement_detected: bool = False
    confidence: float = 0.5


class StrategySelector:
    """Dynamically selects the optimal reasoning strategy and complexity based on adaptive context."""

    def select_strategy(self, context: AdaptiveContext) -> ReasoningStrategy:
        if context.disagreement_detected or context.complexity == ComplexityLevel.ULTIMATE:
            return ReasoningStrategy.DEBATE
        if context.complexity == ComplexityLevel.DEEP:
            return ReasoningStrategy.TREE_OF_THOUGHT
        if context.complexity == ComplexityLevel.NORMAL:
            return ReasoningStrategy.CHAIN_OF_THOUGHT
        return ReasoningStrategy.DIRECT


class DynamicAgentFactory:
    """Spawns specialized temporary agent configurations on-the-fly for unique task needs."""

    def __init__(self, base_factory: AgentFactory) -> None:
        self.factory = base_factory

    def spawn_specialist(self, specialty: str, domain: str) -> AgentInstance:
        agent_id = f"dynamic_{specialty}_{domain}".lower().replace(" ", "_")
        name = f"{specialty.title()} Specialist ({domain})"
        prompt = (
            f"You are a specialized expert in {specialty} focusing on {domain}. "
            "Provide rigorous, evidence-based, precise analysis."
        )
        return self.factory.create_dynamic_agent(
            agent_id=agent_id,
            role="specialist",
            system_prompt=prompt,
            name=name,
            capabilities=[specialty, domain],
        )


class DisagreementTrigger:
    """Detects agent consensus breakdown or high variance to trigger debate/reflection escalation."""

    def __init__(self, threshold: float = 0.4) -> None:
        self.threshold = threshold

    def evaluate_variance(self, outputs: List[str]) -> bool:
        """Evaluate Jaccard distance/variance across agent outputs."""
        if len(outputs) < 2:
            return False

        word_sets = [set(o.lower().split()) for o in outputs]
        similarities = []
        for i in range(len(word_sets)):
            for j in range(i + 1, len(word_sets)):
                union = word_sets[i] | word_sets[j]
                intersection = word_sets[i] & word_sets[j]
                sim = len(intersection) / len(union) if union else 1.0
                similarities.append(sim)

        avg_sim = sum(similarities) / len(similarities) if similarities else 1.0
        return (1.0 - avg_sim) >= self.threshold
