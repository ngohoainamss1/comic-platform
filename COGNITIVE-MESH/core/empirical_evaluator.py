"""
Empirical Performance Evaluator (`empirical_evaluator.py`).
Analyzes actual execution logs, traces, and metrics to produce precise, data-driven optimization decisions.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List


class EmpiricalEvaluator:
    """Evaluates system performance using empirical logs and exact metrics."""

    def __init__(self, reports_dir: str | Path = "reports") -> None:
        self.reports_dir = Path(reports_dir).resolve()

    def analyze_traces(self) -> Dict[str, Any]:
        trace_file = self.reports_dir / "traces.jsonl"
        if not trace_file.exists():
            return {"status": "no_traces_found", "total_spans": 0}

        spans = []
        with open(trace_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    try:
                        spans.append(json.loads(line))
                    except Exception:
                        continue

        if not spans:
            return {"status": "empty_traces", "total_spans": 0}

        total_duration = sum(s.get("duration_ms", 0.0) for s in spans)
        avg_duration = total_duration / len(spans)

        return {
            "status": "success",
            "total_spans": len(spans),
            "avg_duration_ms": round(avg_duration, 2),
            "max_duration_ms": max((s.get("duration_ms", 0.0) for s in spans), default=0.0),
        }
