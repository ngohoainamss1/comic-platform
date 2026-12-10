"""Unit tests for Phase 5 tools, verification (CoVe), evaluation, and security permissions."""
from __future__ import annotations

import pytest
from tools.registry import ToolRegistry, tool
from tools.file_manager import FileManager
from verification.fact_checker import ChainOfVerification
from verification.evaluator import QualityEvaluator
from security.permissions import PermissionManager, PermissionLevel


@pytest.mark.asyncio
async def test_tool_registry_and_execution() -> None:
    registry = ToolRegistry()

    @registry.register(name="add", description="Add two numbers")
    def add_numbers(a: int, b: int) -> int:
        return a + b

    assert registry.get_tool("add") is not None
    result = await registry.execute("add", a=3, b=4)
    assert result == 7


def test_file_manager_workspace(tmp_path: Any) -> None:
    fm = FileManager(root_dir=tmp_path)
    fm.write_file("test.txt", "Hello workspace")
    content = fm.read_file("test.txt")
    assert content == "Hello workspace"
    files = fm.list_files()
    assert "test.txt" in files


def test_chain_of_verification() -> None:
    cove = ChainOfVerification()
    result = cove.verify_claims("Paris is the capital of France.", ["Paris is the capital of France"])
    assert result.confidence == 1.0
    assert len(result.steps) == 1


def test_quality_evaluator() -> None:
    evaluator = QualityEvaluator()
    metrics = evaluator.evaluate("Test request", "This is a comprehensive and well-structured answer explaining the core concepts.")
    assert metrics.overall_score > 0.5


def test_permission_manager() -> None:
    pm = PermissionManager(level=PermissionLevel.READ_ONLY)
    assert pm.is_allowed("read_file")
    assert not pm.is_allowed("write_file")

    pm.block_tool("custom_action")
    assert not pm.is_allowed("custom_action")
