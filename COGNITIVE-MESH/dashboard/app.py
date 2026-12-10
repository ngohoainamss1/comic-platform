"""
Cognitive Mesh — Dashboard & Visualization Report Generator
==========================================================

Provides:
1. CLI visualization report generator (Rich terminal summary + HTML report).
2. FastAPI backend application factory (for web dashboard UI / API integration).
3. Streamlit dashboard rendering helpers (for interactive monitoring).

Usage::

    from dashboard.app import generate_cli_report, create_fastapi_app

    generate_cli_report()
    app = create_fastapi_app()
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from observability.metrics import MetricsCollector
from observability.tracing import get_active_spans

logger = logging.getLogger("cognitive_mesh.dashboard")

_REPORTS_DIR = Path(__file__).resolve().parent.parent / "reports"
_METRICS_JSON = _REPORTS_DIR / "metrics.json"


# ---------------------------------------------------------------------------
# 1. CLI Visualization & HTML Report Generator
# ---------------------------------------------------------------------------


def generate_cli_report(output_html: str | Path | None = None, console: Console | None = None) -> str:
    """Generate a comprehensive CLI and HTML observability report.

    Args:
        output_html: Optional file path to export an HTML summary report.
        console: Optional Rich Console instance.

    Returns:
        The generated HTML report string.
    """
    con = console or Console(stderr=True)
    mc = MetricsCollector()
    metrics_data = mc.to_dict()
    spans = get_active_spans()

    # Print Rich Header
    con.print(Panel.fit(
        "[bold cyan]Cognitive Mesh Ultimate — Observability & Dashboard Report[/]\n"
        f"[dim]Generated at: {datetime.now(timezone.utc).isoformat()}[/]",
        border_style="cyan"
    ))

    # Print Metrics Summary
    mc.print_summary(con)

    # Print Traces Summary
    if spans:
        trace_table = Table(
            title="[bold cyan]Recent Traces / Spans[/]",
            show_header=True,
            header_style="bold magenta",
        )
        trace_table.add_column("Span Name", style="cyan")
        trace_table.add_column("Duration", justify="right", style="green")
        trace_table.add_column("Status", justify="center")
        trace_table.add_column("Trace ID", style="dim")

        for span in spans[-10:]:  # Last 10 spans
            status_style = "green" if span["status"] == "OK" else "bold red"
            trace_table.add_row(
                span["name"],
                f"{span['duration_ms']:.2f}ms",
                f"[{status_style}]{span['status']}[/]",
                span["trace_id"][:12] + "...",
            )
        con.print(trace_table)
    else:
        con.print("[dim]No traces recorded in current session.[/]")

    # Generate HTML Report
    html_content = _build_html_report(metrics_data, spans)
    if output_html:
        dest = Path(output_html)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(html_content, encoding="utf-8")
        logger.info(f"HTML dashboard report exported to {dest.resolve()}")

    return html_content


def _build_html_report(metrics: dict[str, Any], spans: list[dict[str, Any]]) -> str:
    """Build a self-contained HTML diagnostic report."""
    sys_m = metrics.get("system", {})
    agents_m = metrics.get("agents", {})
    models_m = metrics.get("models", {})

    agent_rows = "".join(
        f"<tr><td>{aid}</td><td>{data['invocations']}</td><td>{data['total_tokens']:,}</td>"
        f"<td>{data['avg_latency_s']:.4f}s</td><td>{data['success_rate']*100:.1f}%</td></tr>"
        for aid, data in agents_m.items()
    ) or "<tr><td colspan='5'>No agent data available</td></tr>"

    span_rows = "".join(
        f"<tr><td>{s['name']}</td><td>{s['duration_ms']:.2f}ms</td>"
        f"<td class='{s['status'].lower()}'>{s['status']}</td><td><code>{s['trace_id']}</code></td></tr>"
        for s in spans[-20:]
    ) or "<tr><td colspan='4'>No traces available</td></tr>"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Cognitive Mesh Ultimate Dashboard Report</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; margin: 0; padding: 20px; background: #0f172a; color: #f8fafc; }}
        h1, h2 {{ color: #38bdf8; }}
        .card {{ background: #1e293b; border-radius: 8px; padding: 20px; margin-bottom: 20px; box-shadow: 0 4px 6px -1px rgb(0 0 0 / 0.1); }}
        table {{ width: 100%; border-collapse: collapse; margin-top: 10px; }}
        th, td {{ padding: 10px; text-align: left; border-bottom: 1px solid #334155; }}
        th {{ background: #334155; color: #38bdf8; }}
        .ok {{ color: #4ade80; font-weight: bold; }}
        .error {{ color: #f87171; font-weight: bold; }}
        .metrics-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; }}
        .metric-box {{ background: #0f172a; padding: 15px; border-radius: 6px; border-left: 4px solid #38bdf8; }}
        .metric-value {{ font-size: 24px; font-weight: bold; color: #38bdf8; margin-top: 5px; }}
    </style>
</head>
<body>
    <h1>Cognitive Mesh Ultimate Dashboard Report</h1>
    <p>Generated at: {metrics.get('timestamp', datetime.now(timezone.utc).isoformat())}</p>

    <div class="card">
        <h2>System Overview</h2>
        <div class="metrics-grid">
            <div class="metric-box">
                <div>Total Requests</div>
                <div class="metric-value">{sys_m.get('total_requests', 0)}</div>
            </div>
            <div class="metric-box">
                <div>Total Tokens</div>
                <div class="metric-value">{sys_m.get('total_tokens', 0):,}</div>
            </div>
            <div class="metric-box">
                <div>Avg Latency</div>
                <div class="metric-value">{sys_m.get('avg_latency_s', 0.0):.4f}s</div>
            </div>
            <div class="metric-box">
                <div>Task Success Rate</div>
                <div class="metric-value">{sys_m.get('task_success_rate', 0.0)*100:.1f}%</div>
            </div>
        </div>
    </div>

    <div class="card">
        <h2>Per-Agent Performance</h2>
        <table>
            <thead>
                <tr><th>Agent ID</th><th>Invocations</th><th>Tokens</th><th>Avg Latency</th><th>Success Rate</th></tr>
            </thead>
            <tbody>
                {agent_rows}
            </tbody>
        </table>
    </div>

    <div class="card">
        <h2>Recent Execution Traces</h2>
        <table>
            <thead>
                <tr><th>Span Name</th><th>Duration</th><th>Status</th><th>Trace ID</th></tr>
            </thead>
            <tbody>
                {span_rows}
            </tbody>
        </table>
    </div>
</body>
</html>
"""


# ---------------------------------------------------------------------------
# 2. FastAPI Backend App Factory
# ---------------------------------------------------------------------------


def create_fastapi_app() -> Any:
    """Create and return a FastAPI application for dashboard backend API.

    Returns:
        A :class:`fastapi.FastAPI` instance if installed, or raises/returns a fallback.
    """
    try:
        from fastapi import FastAPI, HTTPException
        from fastapi.responses import HTMLResponse, JSONResponse
    except ImportError:
        raise RuntimeError("FastAPI is not installed. Install it via pip install fastapi uvicorn.")

    app = FastAPI(
        title="Cognitive Mesh Ultimate API & Dashboard",
        description="Backend API for real-time metrics, agent tracing, and system health.",
        version="1.0.0",
    )

    @app.get("/health", summary="Health Check")
    async def health_check() -> dict[str, str]:
        return {"status": "healthy", "service": "cognitive-mesh-dashboard"}

    @app.get("/api/metrics", summary="Get Metrics Summary")
    async def get_metrics() -> dict[str, Any]:
        mc = MetricsCollector()
        return mc.to_dict()

    @app.get("/api/traces", summary="Get Execution Traces")
    async def get_traces() -> list[dict[str, Any]]:
        return get_active_spans()

    @app.get("/", response_class=HTMLResponse, summary="HTML Dashboard Page")
    async def dashboard_home() -> str:
        mc = MetricsCollector()
        return _build_html_report(mc.to_dict(), get_active_spans())

    return app


# ---------------------------------------------------------------------------
# 3. Streamlit Dashboard Rendering Helper
# ---------------------------------------------------------------------------


def render_streamlit_dashboard() -> None:
    """Render components for a Streamlit dashboard (if streamlit is available)."""
    try:
        import streamlit as st
    except ImportError:
        raise RuntimeError("Streamlit is not installed. Install it via pip install streamlit.")

    st.title("🧠 Cognitive Mesh Ultimate — Interactive Dashboard")
    mc = MetricsCollector()
    metrics = mc.to_dict()
    sys_m = metrics.get("system", {})

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Requests", sys_m.get("total_requests", 0))
    col2.metric("Total Tokens", f"{sys_m.get('total_tokens', 0):,}")
    col3.metric("Avg Latency", f"{sys_m.get('avg_latency_s', 0.0):.4f}s")
    col4.metric("Success Rate", f"{sys_m.get('task_success_rate', 0.0)*100:.1f}%")

    st.subheader("Per-Agent Performance")
    agents = metrics.get("agents", {})
    if agents:
        st.json(agents)
    else:
        st.info("No agent metrics recorded yet.")

    st.subheader("Recent Traces")
    spans = get_active_spans()
    if spans:
        st.dataframe(spans)
    else:
        st.info("No traces recorded yet.")
