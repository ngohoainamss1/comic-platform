"""
Unit tests for Enterprise Hierarchical Command & Control Engine.
"""

from __future__ import annotations

import pytest
from core.enterprise_hierarchy import EnterpriseHierarchy


def test_enterprise_hierarchy_delegation() -> None:
    hierarchy = EnterpriseHierarchy()
    task = hierarchy.delegate_task("T-1", "Build secure module", "Security & Safety")

    assert task.assigned_csuite == "chief_coordinator"
    assert task.assigned_head == "zero_trust_enforcer"
    assert task.assigned_specialist == "cybersecurity_expert"
    assert task.status == "DELEGATED"

    # Test rejection workflow
    passed = hierarchy.review_subordinate_work(task, 0.6)
    assert not passed
    assert task.status == "REJECTED"

    # Test approval workflow
    passed_ok = hierarchy.review_subordinate_work(task, 0.95)
    assert passed_ok
    assert task.status == "APPROVED"
