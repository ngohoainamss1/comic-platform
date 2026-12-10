"""Tests for Phase 7 Tracing and Dashboard components."""

from __future__ import annotations

import asyncio
from pathlib import Path
import pytest

from observability.tracing import (
    setup_tracing,
    trace_span,
    trace_block,
    get_active_spans,
    clear_spans,
)
from observability.metrics import MetricsCollector
from dashboard.app import generate_cli_report, _build_html_report, create_fastapi_app


@pytest.fixture(autouse=True)
def clean_tracing_and_metrics():
    """Reset tracing and metrics before and after each test."""
    clear_spans()
    MetricsCollector().reset()
    yield
    clear_spans()
    MetricsCollector().reset()


def test_setup_tracing() -> None:
    """Test setting up tracing."""
    result = setup_tracing(service_name="test-service", enable_langfuse=False)
    assert result is True


def test_trace_block_context_manager() -> None:
    """Test trace_block records spans correctly."""
    with trace_block("test-block", {"custom": "attr"}) as span:
        span.set_attribute("result", 42)

    spans = get_active_spans()
    assert len(spans) == 1
    assert spans[0]["name"] == "test-block"
    assert spans[0]["status"] == "OK"
    assert spans[0]["attributes"]["custom"] == "attr"
    assert spans[0]["attributes"]["result"] == 42


def test_trace_block_exception_handling() -> None:
    """Test trace_block handles exceptions and sets error status."""
    with pytest.raises(ValueError, match="simulated error"):
        with trace_block("error-block") as span:
            raise ValueError("simulated error")

    spans = get_active_spans()
    assert len(spans) == 1
    assert spans[0]["name"] == "error-block"
    assert spans[0]["status"] == "ERROR"
    assert spans[0]["error"] == "simulated error"
    assert spans[0]["attributes"]["error.type"] == "ValueError"


def test_trace_span_decorator_sync() -> None:
    """Test @trace_span decorator on synchronous functions."""
    @trace_span("sync-func", {"env": "test"})
    def sample_sync(x: int) -> int:
        return x * 2

    res = sample_sync(21)
    assert res == 42

    spans = get_active_spans()
    assert len(spans) == 1
    assert spans[0]["name"] == "sync-func"
    assert spans[0]["attributes"]["env"] == "test"
    assert spans[0]["status"] == "OK"


@pytest.mark.asyncio
async def test_trace_span_decorator_async() -> None:
    """Test @trace_span decorator on asynchronous functions."""
    @trace_span("async-func")
    async def sample_async(x: int) -> int:
        await asyncio.sleep(0.01)
        return x * 3

    res = await sample_async(10)
    assert res == 30

    spans = get_active_spans()
    assert len(spans) == 1
    assert spans[0]["name"] == "async-func"
    assert spans[0]["status"] == "OK"


def test_generate_cli_report(tmp_path) -> None:
    """Test generating CLI report and HTML export."""
    mc = MetricsCollector()
    mc.record_request("planner", "gemini-3.5-flash-lite", tokens=100, latency=0.5, success=True)

    with trace_block("report-test-span"):
        pass

    html_path = tmp_path / "report.html"
    html_content = generate_cli_report(output_html=html_path)

    assert "Cognitive Mesh Ultimate Dashboard" in html_content
    assert "planner" in html_content
    assert html_path.exists()
    assert "report-test-span" in html_path.read_text(encoding="utf-8")


def test_build_html_report() -> None:
    """Test building HTML report from dict."""
    metrics = {
        "timestamp": "2026-11-05T00:00:00Z",
        "system": {
            "total_requests": 5,
            "total_tokens": 1250,
            "avg_latency_s": 0.35,
            "task_success_rate": 1.0,
        },
        "agents": {
            "planner": {
                "invocations": 5,
                "total_tokens": 1250,
                "avg_latency_s": 0.35,
                "success_rate": 1.0,
            }
        },
        "models": {},
    }
    spans = [
        {
            "trace_id": "abc123xyz",
            "span_id": "12345",
            "name": "test-span",
            "start_time": "2026-11-05T00:00:00Z",
            "duration_ms": 120.5,
            "status": "OK",
            "attributes": {},
        }
    ]

    html = _build_html_report(metrics, spans)
    assert "Cognitive Mesh Ultimate Dashboard Report" in html
    assert "planner" in html
    assert "test-span" in html


def test_create_fastapi_app_fallback() -> None:
    """Test create_fastapi_app behavior."""
    try:
        import fastapi  # noqa: F401
        app = create_fastapi_app()
        assert app is not None
    except ImportError:
        with pytest.raises(RuntimeError, match="FastAPI is not installed"):
            create_fastapi_app()
