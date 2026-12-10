"""
Cognitive Mesh Agents Package.

This package contains the 10 core agent implementations that form the
Cognitive Mesh multi-agent AI system. Every agent inherits from
:class:`BaseAgent` and specialises in a distinct cognitive function.

Agent Roster
------------
- **PlannerAgent**     – Task decomposition & execution DAG creation.
- **AnalystAgent**     – Deep logic analysis & constraint identification.
- **ExplorerAgent**    – Multi-approach solution generation & ranking.
- **ResearcherAgent**  – Information retrieval & cited synthesis.
- **CreatorAgent**     – Creative / analogical solution design.
- **DeveloperAgent**   – Code generation & technical implementation.
- **ExecutorAgent**    – Tool-usage planning & execution coordination.
- **CriticAgent**      – Adversarial review & weakness detection.
- **VerifierAgent**    – Independent claim verification & consistency.
- **SynthesizerAgent** – Evidence aggregation & final answer production.

Quick Start
-----------
>>> from agents import PlannerAgent, AgentTask
>>> planner = PlannerAgent(name="main-planner")
>>> task = AgentTask(instruction="Build a REST API for user management")
>>> result = await planner.run(task)
>>> print(result.output)
"""

from __future__ import annotations

# --- Base classes & data structures ----------------------------------------
from .base import (
    AgentRole,
    AgentResult,
    AgentTask,
    BaseAgent,
    ModelProviderConfig,
)

# --- Specialized agents ----------------------------------------------------
from .planner import PlannerAgent
from .analyst import AnalystAgent
from .explorer import ExplorerAgent
from .researcher import ResearcherAgent
from .creator import CreatorAgent
from .developer import DeveloperAgent
from .executor import ExecutorAgent
from .critic import CriticAgent
from .verifier import VerifierAgent
from .synthesizer import SynthesizerAgent

__all__ = [
    # Base
    "AgentRole",
    "AgentResult",
    "AgentTask",
    "BaseAgent",
    "ModelProviderConfig",
    # Agents
    "PlannerAgent",
    "AnalystAgent",
    "ExplorerAgent",
    "ResearcherAgent",
    "CreatorAgent",
    "DeveloperAgent",
    "ExecutorAgent",
    "CriticAgent",
    "VerifierAgent",
    "SynthesizerAgent",
]

# ---------------------------------------------------------------------------
# Convenience: role-to-class mapping for dynamic instantiation
# ---------------------------------------------------------------------------

AGENT_REGISTRY: dict[AgentRole, type[BaseAgent]] = {
    AgentRole.PLANNER: PlannerAgent,
    AgentRole.ANALYST: AnalystAgent,
    AgentRole.EXPLORER: ExplorerAgent,
    AgentRole.RESEARCHER: ResearcherAgent,
    AgentRole.CREATOR: CreatorAgent,
    AgentRole.DEVELOPER: DeveloperAgent,
    AgentRole.EXECUTOR: ExecutorAgent,
    AgentRole.CRITIC: CriticAgent,
    AgentRole.VERIFIER: VerifierAgent,
    AgentRole.SYNTHESIZER: SynthesizerAgent,
}


def create_agent(
    role: AgentRole | str,
    *,
    name: str | None = None,
    agent_id: str | None = None,
    model_provider: ModelProviderConfig | None = None,
    config: dict | None = None,
) -> BaseAgent:
    """Factory function to create an agent by role.

    Args:
        role: The role enum value or its string name (e.g. ``"planner"``).
        name: Optional human-readable name for the agent instance.
        agent_id: Optional unique ID; auto-generated if omitted.
        model_provider: LLM backend configuration.
        config: Agent-specific configuration dict.

    Returns:
        An instance of the appropriate agent subclass.

    Raises:
        ValueError: If the role string is not recognised.
    """
    if isinstance(role, str):
        try:
            role = AgentRole(role.lower())
        except ValueError:
            valid = ", ".join(r.value for r in AgentRole)
            raise ValueError(
                f"Unknown agent role {role!r}. Valid roles: {valid}"
            ) from None

    agent_cls = AGENT_REGISTRY[role]
    return agent_cls(
        name=name,
        agent_id=agent_id,
        model_provider=model_provider,
        config=config,
    )
