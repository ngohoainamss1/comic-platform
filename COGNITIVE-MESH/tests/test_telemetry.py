"""
Unit tests for Dify-Inspired OpenTelemetry Telemetry Standardizer.
"""

from __future__ import annotations

import pytest
from pathlib import Path
from observability.telemetry import OTelSpan, OpenTelemetryExporter


def test_otel_telemetry_export(tmp_path: Any) -> None:
    export_file = tmp_path / "test_otel.jsonl"
    exporter = OpenTelemetryExporter(export_path=export_file)

    span = OTelSpan(
        trace_id="trace_123",
        span_id="span_456",
        parent_span_id=None,
        name="agent_execution",
        start_time=1000.0,
        end_time=1001.5,
        attributes={"agent_id": "analyst", "tokens": 150},
    )

    exporter.export_span(span)
    assert export_file.exists()
    content = export_file.read_text(encoding="utf-8")
    assert "trace_123" in content
    assert "analyst" in content
