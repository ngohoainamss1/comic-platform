"""
COGNITIVE-MESH Core Orchestration Engine.

This package contains the central orchestration components for the
Cognitive Mesh Ultimate multi-agent AI system:

- **StateManager**: Persistent task state with SQLite backend.
- **MetaBrain**: Complexity router and task planner.
- **Scheduler**: Async DAG-based task scheduler with concurrency control.
- **Orchestrator**: End-to-end pipeline orchestrating the full agent lifecycle.
- **AgentFactory**: Dynamic agent creation and lifecycle management.
"""

from core.state_manager import TaskState, AgentResult, StateManager
from core.meta_brain import MetaBrain, TaskPlan, ComplexityLevel
from core.scheduler import Scheduler, ScheduledTask, TaskPriority
from core.orchestrator import Orchestrator, CognitiveMeshResult
from core.agent_factory import AgentFactory, AgentConfig, AgentInstance

__all__ = [
    "TaskState",
    "AgentResult",
    "StateManager",
    "MetaBrain",
    "TaskPlan",
    "ComplexityLevel",
    "Scheduler",
    "ScheduledTask",
    "TaskPriority",
    "Orchestrator",
    "CognitiveMeshResult",
    "AgentFactory",
    "AgentConfig",
    "AgentInstance",
]
