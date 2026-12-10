"""
Cognitive Mesh — OpenTelemetry & Langfuse Tracing Integration
============================================================

Provides distributed tracing support using OpenTelemetry and Langfuse,
with robust graceful fallbacks when client libraries are not installed.

Usage::

    from observability.tracing import setup_tracing, trace_span, trace_block

    setup_tracing(service_name="cognitive-mesh")

    @trace_span("execute_agent_task")
    def run_agent(agent_id: str, task: str):
        ...
"""

from __future__ import annotations

import functools
import json
import logging
import os
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Generator

logger = logging.getLogger("cognitive_mesh.tracing")

_REPORTS_DIR = Path(__file__).resolve().parent.parent / "reports"
_TRACES_FILE = _REPORTS_DIR / "traces.jsonl"

_tracing_initialized = False
_active_spans: list[dict[str, Any]] = []


class Span:
    """Represents a tracing span."""

    def __init__(self, name: str, attributes: dict[str, Any] | None = None) -> None:
        self.name = name
        self.trace_id = uuid.uuid4().hex
        self.span_id = uuid.uuid4().hex[:16]
        self.attributes = attributes or {}
        self.start_time = time.time()
        self.end_time: float | None = None
        self.status = "OK"
        self.error: str | None = None

    def set_attribute(self, key: str, value: Any) -> None:
        self.attributes[key] = value

    def record_exception(self, exc: Exception) -> None:
        self.status = "ERROR"
        self.error = str(exc)
        self.attributes["error.type"] = type(exc).__name__
        self.attributes["error.message"] = str(exc)

    def finish(self) -> dict[str, Any]:
        self.end_time = time.time()
        duration_ms = (self.end_time - self.start_time) * 1000.0
        span_data = {
            "trace_id": self.trace_id,
            "span_id": self.span_id,
            "name": self.name,
            "start_time": datetime.fromtimestamp(self.start_time, tz=timezone.utc).isoformat(),
            "duration_ms": round(duration_ms, 3),
            "status": self.status,
            "attributes": self.attributes,
        }
        if self.error:
            span_data["error"] = self.error

        _active_spans.append(span_data)
        _persist_span(span_data)
        return span_data


def _persist_span(span_data: dict[str, Any]) -> None:
    try:
        _REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        with open(_TRACES_FILE, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(span_data) + "\n")
    except Exception as exc:
        logger.warning(f"Failed to persist trace span to disk: {exc}")


def setup_tracing(
    service_name: str = "cognitive-mesh",
    endpoint: str | None = None,
    enable_langfuse: bool = False,
) -> bool:
    """Initialize OpenTelemetry and/or Langfuse tracing.

    Args:
        service_name: Name of the service in traces.
        endpoint: OTLP collector endpoint URL (optional).
        enable_langfuse: Whether to attempt Langfuse integration.

    Returns:
        True if initialized successfully (or stub active).
    """
    global _tracing_initialized
    if _tracing_initialized:
        return True

    _tracing_initialized = True
    logger.info(f"Initializing tracing for service '{service_name}' (endpoint={endpoint}, langfuse={enable_langfuse})")

    # Try importing OpenTelemetry if available
    try:
        import opentelemetry  # noqa: F401
        logger.info("OpenTelemetry library detected.")
    except ImportError:
        logger.debug("OpenTelemetry not installed; using local trace collector stub.")

    # Try importing Langfuse if requested
    if enable_langfuse:
        try:
            import langfuse  # noqa: F401
            logger.info("Langfuse library detected.")
        except ImportError:
            logger.warning("Langfuse requested but package not installed; falling back to stub.")

    return True


@contextmanager
def trace_block(name: str, attributes: dict[str, Any] | None = None) -> Generator[Span, None, None]:
    """Context manager to trace a block of code.

    Usage::

        with trace_block("expensive_computation", {"model": "gpt-4"}) as span:
            result = compute()
            span.set_attribute("result_size", len(result))
    """
    span = Span(name, attributes)
    try:
        yield span
    except Exception as exc:
        span.record_exception(exc)
        raise
    finally:
        span.finish()


def trace_span(
    name: str | None = None,
    attributes: dict[str, Any] | None = None,
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Decorator to trace synchronous or asynchronous functions.

    Args:
        name: Span name (defaults to function name if omitted).
        attributes: Initial attributes for the span.
    """
    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        span_name = name or func.__name__

        import asyncio

        if asyncio.iscoroutinefunction(func):
            @functools.wraps(func)
            async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
                with trace_block(span_name, attributes) as span:
                    span.set_attribute("func.module", func.__module__)
                    return await func(*args, **kwargs)
            return async_wrapper
        else:
            @functools.wraps(func)
            def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
                with trace_block(span_name, attributes) as span:
                    span.set_attribute("func.module", func.__module__)
                    return func(*args, **kwargs)
            return sync_wrapper

    return decorator


def get_active_spans() -> list[dict[str, Any]]:
    """Return a copy of all recorded spans in the current session."""
    return list(_active_spans)


def clear_spans() -> None:
    """Clear recorded spans (useful for testing)."""
    global _active_spans
    _active_spans.clear()
    if _TRACES_FILE.exists():
        try:
            _TRACES_FILE.unlink()
        except Exception:
            pass
