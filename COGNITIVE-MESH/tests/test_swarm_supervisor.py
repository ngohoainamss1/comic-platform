"""
Unit tests for Hierarchical Swarm Supervisor.
"""

from __future__ import annotations

import pytest
from core.swarm_supervisor import SwarmSupervisor


def test_swarm_supervisor_quality_gate() -> None:
    sup = SwarmSupervisor("ChiefMasterCoordinator")
    t1 = sup.add_task("task_1", "Write code", "developer")
    
    # Fail quality gate
    assert not sup.evaluate_quality(t1, "too short")
    assert t1.status == "REJECTED"

    # Pass quality gate
    assert sup.evaluate_quality(t1, "This is a comprehensive and robust implementation of the requested module.")
    assert t1.status == "APPROVED"
