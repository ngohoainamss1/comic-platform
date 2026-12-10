"""
Enterprise Hierarchical Command & Control Engine (`enterprise_hierarchy.py`).
Enforces strict C-Suite -> Department Head -> Specialist Engineer delegation and reporting structures.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
import structlog

logger = structlog.get_logger(__name__)


@dataclass
class EnterpriseTask:
    task_id: str
    title: str
    assigned_csuite: str
    assigned_head: str
    assigned_specialist: str
    status: str = "PENDING"  # PENDING, DELEGATED, IN_PROGRESS, REVIEW, APPROVED, REJECTED
    review_notes: str = ""


class EnterpriseHierarchy:
    """Manages multi-tier command chain and reporting lines."""

    def __init__(self) -> None:
        self.departments = {
            "Architecture & Strategy": {"head": "macro_strategist_agent", "staff": ["systems_architect", "cloud_architect"]},
            "Audit & Compliance": {"head": "code_auditor_agent", "staff": ["critic", "ethics_ai_auditor", "constitutional_ai_guard"]},
            "Algorithm & MCTS": {"head": "monte_carlo_optimizer", "staff": ["ast_tree_transformer", "policy_gradient_tuner"]},
            "Engineering & TDD": {"head": "tdd_code_generator", "staff": ["developer", "refactoring_agent", "test_synthesizer_agent"]},
            "Security & Safety": {"head": "zero_trust_enforcer", "staff": ["cybersecurity_expert", "rollback_sentinel_agent", "verifier"]}
        }

    def delegate_task(self, task_id: str, title: str, department_name: str) -> EnterpriseTask:
        dept = self.departments.get(department_name, self.departments["Engineering & TDD"])
        head = dept["head"]
        specialist = dept["staff"][0] if dept["staff"] else "developer"

        task = EnterpriseTask(
            task_id=task_id,
            title=title,
            assigned_csuite="chief_coordinator",
            assigned_head=head,
            assigned_specialist=specialist,
            status="DELEGATED"
        )
        return task

    def review_subordinate_work(self, task: EnterpriseTask, output_quality_score: float) -> bool:
        """Department head reviews work; if score < 0.8, rejects for revision."""
        if output_quality_score < 0.8:
            task.status = "REJECTED"
            task.review_notes = f"Rejected by Department Head ({task.assigned_head}): Quality score {output_quality_score} below 0.8 threshold."
            return False
        task.status = "APPROVED"
        task.review_notes = f"Approved by Department Head ({task.assigned_head}) with score {output_quality_score}."
        return True
