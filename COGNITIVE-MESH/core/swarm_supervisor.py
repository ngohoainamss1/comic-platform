"""
Hierarchical Swarm Supervisor (`swarm_supervisor.py`).
Inspired by CrewAI & OpenAI Swarm hierarchical processes, supervising agent teams
and executing automated quality gates.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass
class SwarmTask:
    task_id: str
    description: str
    assigned_agent: str
    status: str = "PENDING"
    result: Optional[Any] = None


class SwarmSupervisor:
    """Supervises hierarchical agent swarms, enforcing quality gates and re-delegation."""

    def __init__(self, supervisor_name: str = "ChiefMasterCoordinator") -> None:
        self.supervisor_name = supervisor_name
        self.tasks: List[SwarmTask] = []

    def add_task(self, task_id: str, description: str, assigned_agent: str) -> SwarmTask:
        task = SwarmTask(task_id=task_id, description=description, assigned_agent=assigned_agent)
        self.tasks.append(task)
        return task

    def evaluate_quality(self, task: SwarmTask, output_content: str) -> bool:
        """Enforce quality gate: reject empty or insufficient outputs."""
        if not output_content or len(output_content.strip()) < 10:
            task.status = "REJECTED"
            return False
        task.status = "APPROVED"
        return True
