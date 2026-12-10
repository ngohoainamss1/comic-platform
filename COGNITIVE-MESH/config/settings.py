"""Typed environment-backed runtime settings for Cognitive Mesh.

Environment variables take precedence over values in the project's ``.env`` file.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
_ENV_FILE = _PROJECT_ROOT / ".env"
_DEFAULT_BASE_URL = "http://localhost:8317/v1"
_DEFAULT_API_KEY = ""
_DEFAULT_MODEL_ID = "gemini-3.5-flash-lite"
_DEFAULT_CHIEF_MODEL_ID = "gemini-3.5-flash-lite"
_DEFAULT_WORKER_MODEL_ID = "gemini-3.5-flash-lite"
_DEFAULT_REQUEST_TIMEOUT = 60.0
_DEFAULT_HEALTH_TIMEOUT = 10.0


@dataclass(frozen=True, slots=True)
class Settings:
    """Configuration used by the CLI's OpenAI-compatible proxy client."""

    base_url: str = _DEFAULT_BASE_URL
    api_key: str = _DEFAULT_API_KEY
    model_id: str = _DEFAULT_MODEL_ID
    chief_model_id: str = _DEFAULT_CHIEF_MODEL_ID
    worker_model_id: str = _DEFAULT_WORKER_MODEL_ID
    request_timeout: float = _DEFAULT_REQUEST_TIMEOUT
    health_timeout: float = _DEFAULT_HEALTH_TIMEOUT


def _positive_float(name: str, value: str, default: float) -> float:
    """Parse a positive floating-point environment value or use its default."""
    try:
        parsed = float(value)
    except ValueError:
        return default
    return parsed if parsed > 0 else default


def load_settings() -> Settings:
    """Load settings from ``.env`` and the process environment.

    Existing process environment variables are not overwritten by ``.env``.
    """
    load_dotenv(_ENV_FILE, override=False)

    default_model = os.getenv("DEFAULT_MODEL", _DEFAULT_MODEL_ID)
    chief_model = os.getenv("CHIEF_MODEL", _DEFAULT_CHIEF_MODEL_ID)
    worker_model = os.getenv("WORKER_MODEL", _DEFAULT_WORKER_MODEL_ID)

    return Settings(
        base_url=os.getenv("EASYCLI_BASE_URL", _DEFAULT_BASE_URL).rstrip("/"),
        api_key=os.getenv("EASYCLI_API_KEY", _DEFAULT_API_KEY),
        model_id=default_model,
        chief_model_id=chief_model,
        worker_model_id=worker_model,
        request_timeout=_positive_float(
            "REQUEST_TIMEOUT",
            os.getenv("REQUEST_TIMEOUT", str(_DEFAULT_REQUEST_TIMEOUT)),
            _DEFAULT_REQUEST_TIMEOUT,
        ),
        health_timeout=_positive_float(
            "HEALTH_TIMEOUT",
            os.getenv("HEALTH_TIMEOUT", str(_DEFAULT_HEALTH_TIMEOUT)),
            _DEFAULT_HEALTH_TIMEOUT,
        ),
    )


settings = load_settings()