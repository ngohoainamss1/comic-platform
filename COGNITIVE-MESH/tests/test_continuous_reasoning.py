import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pytest
import asyncio
from unittest.mock import AsyncMock
from core.continuous_deep_reasoning import ContinuousDeepReasoningManager
from core.orchestrator import CognitiveMeshResult

@pytest.mark.asyncio
async def test_continuous_deep_reasoning_manager():
    mock_orchestrator = AsyncMock()
    mock_result = CognitiveMeshResult(
        task_id="test-1",
        success=True,
        output="Deep reasoning optimized output",
        confidence=0.95
    )
    mock_orchestrator.process.return_value = mock_result

    manager = ContinuousDeepReasoningManager(mock_orchestrator, max_duration_minutes=1)
    # Limit duration artificially for testing by overriding seconds
    manager.max_duration_seconds = 2.0

    session = await manager.execute_deep_reasoning_session("Test complex architectural task")

    assert session["success"] is True
    assert session["best_output"] == "Deep reasoning optimized output"
    assert session["confidence"] == 0.95
    assert session["total_iterations"] >= 1
