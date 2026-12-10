"""
Cognitive Mesh — Metrics Collection
=====================================

Singleton :class:`MetricsCollector` that tracks request counts, token usage,
latency, error rates, and per-agent / per-model breakdowns.

Usage::

    from observability.metrics import MetricsCollector

    mc = MetricsCollector()          # always returns the same instance
    mc.record_request("planner", "gemini-3.5-flash-lite", tokens=320, latency=0.45)
    mc.record_error("planner", "timeout")
    mc.print_summary()
    mc.export_json("reports/metrics.json")
"""

from __future__ import annotations

import json
import threading
import time
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from rich.console import Console
from rich.table import Table


# ---------------------------------------------------------------------------
# Data containers
# ---------------------------------------------------------------------------


@dataclass
class _AgentMetrics:
    """Per-agent cumulative metrics."""

    invocations: int = 0
    total_tokens: int = 0
    total_latency: float = 0.0
    errors: int = 0
    successes: int = 0

    @property
    def avg_latency(self) -> float:
        """Average latency in seconds (0.0 when no invocations)."""
        return self.total_latency / self.invocations if self.invocations else 0.0

    @property
    def error_rate(self) -> float:
        """Error rate as a fraction in [0, 1]."""
        total = self.successes + self.errors
        return self.errors / total if total else 0.0

    @property
    def success_rate(self) -> float:
        """Success rate as a fraction in [0, 1]."""
        return 1.0 - self.error_rate


@dataclass
class _ModelMetrics:
    """Per-model cumulative metrics."""

    requests: int = 0
    total_tokens: int = 0
    total_latency: float = 0.0
    errors: int = 0

    @property
    def avg_latency(self) -> float:
        return self.total_latency / self.requests if self.requests else 0.0


@dataclass
class _SystemMetrics:
    """Global system-wide counters."""

    total_requests: int = 0
    total_tokens: int = 0
    total_latency: float = 0.0
    total_errors: int = 0
    total_successes: int = 0
    start_time: float = field(default_factory=time.monotonic)

    @property
    def avg_latency(self) -> float:
        return self.total_latency / self.total_requests if self.total_requests else 0.0

    @property
    def error_rate(self) -> float:
        total = self.total_successes + self.total_errors
        return self.total_errors / total if total else 0.0

    @property
    def task_success_rate(self) -> float:
        return 1.0 - self.error_rate

    @property
    def uptime_seconds(self) -> float:
        return time.monotonic() - self.start_time


# ---------------------------------------------------------------------------
# Singleton MetricsCollector
# ---------------------------------------------------------------------------


class MetricsCollector:
    """Thread-safe singleton that aggregates operational metrics.

    Every call to ``MetricsCollector()`` returns the **same** instance so that
    metrics are globally consistent regardless of where they are recorded.

    Attributes:
        system: Global system-wide counters.
        agents: Per-agent metrics dict.
        models: Per-model metrics dict.
    """

    _instance: MetricsCollector | None = None
    _lock: threading.Lock = threading.Lock()

    def __new__(cls) -> MetricsCollector:  # noqa: D102
        with cls._lock:
            if cls._instance is None:
                inst = super().__new__(cls)
                inst._init_metrics()
                cls._instance = inst
            return cls._instance

    # -- Initialisation -------------------------------------------------------

    def _init_metrics(self) -> None:
        """Initialise internal metric stores (called once)."""
        self.system = _SystemMetrics()
        self.agents: dict[str, _AgentMetrics] = defaultdict(_AgentMetrics)
        self.models: dict[str, _ModelMetrics] = defaultdict(_ModelMetrics)
        self._record_lock = threading.Lock()

    # -- Recording API --------------------------------------------------------

    def record_request(
        self,
        agent_id: str,
        model: str,
        *,
        tokens: int = 0,
        latency: float = 0.0,
        success: bool = True,
    ) -> None:
        """Record a completed LLM request.

        Args:
            agent_id: Identifier of the agent that issued the request.
            model: Model ID used for the request.
            tokens: Total tokens consumed (prompt + completion).
            latency: Wall-clock latency in seconds.
            success: Whether the request succeeded.
        """
        with self._record_lock:
            # System
            self.system.total_requests += 1
            self.system.total_tokens += tokens
            self.system.total_latency += latency
            if success:
                self.system.total_successes += 1
            else:
                self.system.total_errors += 1

            # Agent
            am = self.agents[agent_id]
            am.invocations += 1
            am.total_tokens += tokens
            am.total_latency += latency
            if success:
                am.successes += 1
            else:
                am.errors += 1

            # Model
            mm = self.models[model]
            mm.requests += 1
            mm.total_tokens += tokens
            mm.total_latency += latency
            if not success:
                mm.errors += 1

    def record_error(self, agent_id: str, error_type: str = "unknown") -> None:
        """Record an error for an agent without a full request record.

        Args:
            agent_id: Identifier of the agent.
            error_type: Category of error (for future breakdown).
        """
        with self._record_lock:
            self.system.total_errors += 1
            am = self.agents[agent_id]
            am.errors += 1

    # -- Reporting API --------------------------------------------------------

    def to_dict(self) -> dict[str, Any]:
        """Serialise all metrics to a plain dict (JSON-safe).

        Returns:
            Nested dict containing system, per-agent, and per-model metrics.
        """
        with self._record_lock:
            return {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "system": {
                    "total_requests": self.system.total_requests,
                    "total_tokens": self.system.total_tokens,
                    "avg_latency_s": round(self.system.avg_latency, 4),
                    "error_rate": round(self.system.error_rate, 4),
                    "task_success_rate": round(self.system.task_success_rate, 4),
                    "uptime_s": round(self.system.uptime_seconds, 2),
                },
                "agents": {
                    aid: {
                        "invocations": am.invocations,
                        "total_tokens": am.total_tokens,
                        "avg_latency_s": round(am.avg_latency, 4),
                        "error_rate": round(am.error_rate, 4),
                        "success_rate": round(am.success_rate, 4),
                    }
                    for aid, am in self.agents.items()
                },
                "models": {
                    mid: {
                        "requests": mm.requests,
                        "total_tokens": mm.total_tokens,
                        "avg_latency_s": round(mm.avg_latency, 4),
                        "errors": mm.errors,
                    }
                    for mid, mm in self.models.items()
                },
            }

    def export_json(self, path: str | Path) -> Path:
        """Write the metrics snapshot to a JSON file.

        Args:
            path: Destination file path.

        Returns:
            Resolved :class:`Path` of the written file.
        """
        dest = Path(path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        with open(dest, "w", encoding="utf-8") as fh:
            json.dump(self.to_dict(), fh, indent=2)
        return dest.resolve()

    def print_summary(self, console: Console | None = None) -> None:
        """Pretty-print a metrics summary table using Rich.

        Args:
            console: Optional :class:`Console` to print to (defaults to stderr).
        """
        con = console or Console(stderr=True)
        data = self.to_dict()

        # -- System table -----------------------------------------------------
        sys_table = Table(
            title="[bold cyan]System Metrics[/]",
            show_header=True,
            header_style="bold magenta",
        )
        sys_table.add_column("Metric", style="cyan", min_width=20)
        sys_table.add_column("Value", justify="right", style="green")

        sys_data = data["system"]
        sys_table.add_row("Total Requests", str(sys_data["total_requests"]))
        sys_table.add_row("Total Tokens", f"{sys_data['total_tokens']:,}")
        sys_table.add_row("Avg Latency", f"{sys_data['avg_latency_s']:.4f}s")
        sys_table.add_row(
            "Error Rate", f"{sys_data['error_rate'] * 100:.2f}%"
        )
        sys_table.add_row(
            "Success Rate", f"{sys_data['task_success_rate'] * 100:.2f}%"
        )
        sys_table.add_row("Uptime", f"{sys_data['uptime_s']:.1f}s")
        con.print(sys_table)

        # -- Agent table ------------------------------------------------------
        if data["agents"]:
            agent_table = Table(
                title="[bold cyan]Per-Agent Metrics[/]",
                show_header=True,
                header_style="bold magenta",
            )
            agent_table.add_column("Agent", style="cyan")
            agent_table.add_column("Invocations", justify="right")
            agent_table.add_column("Tokens", justify="right")
            agent_table.add_column("Avg Latency", justify="right")
            agent_table.add_column("Success %", justify="right")

            for aid, am in data["agents"].items():
                agent_table.add_row(
                    aid,
                    str(am["invocations"]),
                    f"{am['total_tokens']:,}",
                    f"{am['avg_latency_s']:.4f}s",
                    f"{am['success_rate'] * 100:.1f}%",
                )
            con.print(agent_table)

        # -- Model table ------------------------------------------------------
        if data["models"]:
            model_table = Table(
                title="[bold cyan]Per-Model Metrics[/]",
                show_header=True,
                header_style="bold magenta",
            )
            model_table.add_column("Model", style="cyan")
            model_table.add_column("Requests", justify="right")
            model_table.add_column("Tokens", justify="right")
            model_table.add_column("Avg Latency", justify="right")
            model_table.add_column("Errors", justify="right")

            for mid, mm in data["models"].items():
                model_table.add_row(
                    mid,
                    str(mm["requests"]),
                    f"{mm['total_tokens']:,}",
                    f"{mm['avg_latency_s']:.4f}s",
                    str(mm["errors"]),
                )
            con.print(model_table)

    def reset(self) -> None:
        """Reset all metrics to zero.  Useful for benchmarking."""
        with self._record_lock:
            self._init_metrics()
