"""
Unit tests for OpenAI Swarm Handoffs and OpenHands Autonomous Dev Loop.
"""

from __future__ import annotations

import pytest
from core.handoffs import create_handoff, parse_handoff
from core.dev_loop import AutonomousDevLoop


def test_agent_handoffs() -> None:
    cmd = create_handoff("developer", "needs code implementation")
    assert cmd == "__HANDOFF_TO_developer__: needs code implementation"

    parsed = parse_handoff("Please check this. __HANDOFF_TO_developer__: needs code implementation.")
    assert parsed == "developer"

    assert parse_handoff("No handoff here.") is None


def test_autonomous_dev_loop() -> None:
    loop = AutonomousDevLoop()
    # Test running pytest on existing tests
    success, output = loop.run_tests("COGNITIVE-MESH/tests/test_settings.py")
    assert success
    assert "test_" in output
