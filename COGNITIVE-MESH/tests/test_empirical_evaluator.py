"""
Unit tests for Empirical Performance Evaluator.
"""

from __future__ import annotations

import pytest
from pathlib import Path
from core.empirical_evaluator import EmpiricalEvaluator


def test_empirical_evaluator(tmp_path: Any) -> None:
    reports = tmp_path / "reports"
    reports.mkdir()
    trace_file = reports / "traces.jsonl"
    trace_file.write_text('{"span_id": "1", "duration_ms": 120.5}\n{"span_id": "2", "duration_ms": 80.0}\n', encoding="utf-8")

    evaluator = EmpiricalEvaluator(reports_dir=reports)
    metrics = evaluator.analyze_traces()

    assert metrics["status"] == "success"
    assert metrics["total_spans"] == 2
    assert metrics["avg_duration_ms"] == 100.25
    assert metrics["max_duration_ms"] == 120.5
