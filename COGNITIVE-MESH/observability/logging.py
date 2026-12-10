"""
Cognitive Mesh — Structured Logging
====================================

Configures structlog with Rich console output and file-based logging.
Provides sanitized request/response logging (no API keys leaked).

Usage::

    from observability.logging import setup_logging, get_logger

    setup_logging(level="DEBUG")
    log = get_logger("my_component")
    log.info("processing", agent_id="planner", task_id="t-001")
"""

from __future__ import annotations

import logging
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import structlog
from rich.console import Console
from rich.logging import RichHandler

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_REPORTS_DIR = Path(__file__).resolve().parent.parent / "reports"
_API_KEY_PATTERN = re.compile(
    r"(api[_-]?key|authorization|bearer|token|secret)"
    r"[\s:=]+['\"]?([^\s'\"]{4})[^\s'\"]*",
    re.IGNORECASE,
)
_SENSITIVE_HEADERS = {"authorization", "x-api-key", "api-key", "cookie"}

_configured = False


# ---------------------------------------------------------------------------
# Sanitisation helpers
# ---------------------------------------------------------------------------


def _redact_value(value: str) -> str:
    """Redact a sensitive value, keeping only the first 4 characters."""
    if len(value) <= 4:
        return "****"
    return value[:4] + "****"


def sanitize_text(text: str) -> str:
    """Remove API keys and secrets from arbitrary text.

    Args:
        text: Raw text that may contain secrets.

    Returns:
        Text with secrets replaced by ``<first-4-chars>****``.
    """
    def _replacer(match: re.Match[str]) -> str:
        prefix = match.group(0)[: match.start(2) - match.start(0)]
        visible = match.group(2)
        return f"{prefix}{visible}****"

    return _API_KEY_PATTERN.sub(_replacer, text)


def sanitize_headers(headers: dict[str, str]) -> dict[str, str]:
    """Return a copy of *headers* with sensitive values redacted.

    Args:
        headers: HTTP-style header mapping.

    Returns:
        New dict with values of sensitive keys redacted.
    """
    sanitized: dict[str, str] = {}
    for key, value in headers.items():
        if key.lower() in _SENSITIVE_HEADERS:
            sanitized[key] = _redact_value(value)
        else:
            sanitized[key] = value
    return sanitized


# ---------------------------------------------------------------------------
# Structlog processors
# ---------------------------------------------------------------------------


def _add_timestamp(
    logger: logging.Logger,
    method_name: str,
    event_dict: dict[str, Any],
) -> dict[str, Any]:
    """Inject an ISO-8601 UTC timestamp into every log event."""
    event_dict["timestamp"] = datetime.now(timezone.utc).isoformat()
    return event_dict


def _sanitize_event(
    logger: logging.Logger,
    method_name: str,
    event_dict: dict[str, Any],
) -> dict[str, Any]:
    """Scrub secrets from all string values in the event dict."""
    for key, value in event_dict.items():
        if isinstance(value, str):
            event_dict[key] = sanitize_text(value)
        elif isinstance(value, dict):
            # Sanitise nested dicts (e.g. headers)
            event_dict[key] = {
                k: sanitize_text(v) if isinstance(v, str) else v
                for k, v in value.items()
            }
    return event_dict


def _drop_color_args(
    logger: logging.Logger,
    method_name: str,
    event_dict: dict[str, Any],
) -> dict[str, Any]:
    """Remove internal Rich/structlog colour keys that clutter file logs."""
    event_dict.pop("_color", None)
    return event_dict


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def setup_logging(
    level: str = "INFO",
    log_to_file: bool = True,
    console: Console | None = None,
) -> None:
    """Configure structured logging for the entire application.

    Call this **once** at startup (e.g. in ``main.py``).

    Args:
        level: Minimum log level (``DEBUG``, ``INFO``, ``WARNING``, ``ERROR``).
        log_to_file: Whether to also write logs to ``reports/cognitive_mesh.log``.
        console: Optional Rich :class:`Console` instance to reuse.
    """
    global _configured  # noqa: PLW0603
    if _configured:
        return
    _configured = True

    numeric_level = getattr(logging, level.upper(), logging.INFO)

    # -- Rich console handler -------------------------------------------------
    rich_console = console or Console(stderr=True)
    rich_handler = RichHandler(
        console=rich_console,
        rich_tracebacks=True,
        tracebacks_show_locals=False,
        show_path=False,
        markup=True,
    )
    rich_handler.setLevel(numeric_level)

    handlers: list[logging.Handler] = [rich_handler]

    # -- File handler ---------------------------------------------------------
    if log_to_file:
        _REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        log_path = _REPORTS_DIR / "cognitive_mesh.log"
        file_handler = logging.FileHandler(str(log_path), encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)  # capture everything to file
        file_formatter = logging.Formatter(
            "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%dT%H:%M:%S%z",
        )
        file_handler.setFormatter(file_formatter)
        handlers.append(file_handler)

    # -- Root logger ----------------------------------------------------------
    root = logging.getLogger()
    root.setLevel(logging.DEBUG)
    root.handlers.clear()
    for handler in handlers:
        root.addHandler(handler)

    # -- Structlog configuration ----------------------------------------------
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.stdlib.add_log_level,
            _add_timestamp,
            _sanitize_event,
            _drop_color_args,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    # Silence noisy third-party loggers
    for noisy in ("httpx", "httpcore", "asyncio", "urllib3", "aiosqlite"):
        logging.getLogger(noisy).setLevel(logging.WARNING)


def get_logger(name: str, **initial_context: Any) -> structlog.stdlib.BoundLogger:
    """Return a bound structlog logger with optional initial context.

    Args:
        name: Logger name (typically the module or component name).
        **initial_context: Key-value pairs bound to every log entry
            from this logger (e.g. ``agent_id="planner"``).

    Returns:
        A :class:`structlog.stdlib.BoundLogger` instance.

    Example::

        log = get_logger("orchestrator", task_id="t-042")
        log.info("dispatching", target_agent="research")
    """
    bound: structlog.stdlib.BoundLogger = structlog.get_logger(name)
    if initial_context:
        bound = bound.bind(**initial_context)
    return bound
