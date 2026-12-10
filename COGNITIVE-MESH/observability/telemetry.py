"""
Dify-Inspired OpenTelemetry Telemetry Standardizer (`telemetry.py`).
Standardizes agent execution metrics, tracing spans, and RAG retrieval events into OpenTelemetry-compatible format.
"""

from __future__ import annotations

import time
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional


@dataclass
class OTelSpan:
    trace_id: str
    span_id: str
    parent_span_id: Optional[str]
    name: str
    start_time: float
    end_time: float
    attributes: Dict[str, Any] = field(default_factory=dict)
    status: str = "OK"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "trace_id": self.trace_id,
            "span_id": self.span_id,
            "parent_span_id": self.parent_span_id,
            "name": self.name,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "duration_ms": round((self.end_time - self.start_time) * 1000.0, 2),
            "attributes": self.attributes,
            "status": self.status,
        }


class OpenTelemetryExporter:
    """Exports standardized telemetry spans for Dify/Langfuse observability ingestion."""

    def __init__(self, export_path: str | Path = "reports/otel_telemetry.jsonl") -> None:
        self.export_path = Path(export_path)
        self.export_path.parent.mkdir(parents=True, exist_ok=True)

    def export_span(self, span: OTelSpan) -> None:
        line = json.dumps(span.to_dict(), ensure_ascii=False)
        with open(self.export_path, "a", encoding="utf-8") as f:
            f.write(line + "\n")
