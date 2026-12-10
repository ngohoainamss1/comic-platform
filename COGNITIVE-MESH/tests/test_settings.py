"""Tests for environment-backed runtime settings."""

from __future__ import annotations

import importlib

settings_module = importlib.import_module("config.settings")
from config.settings import load_settings


def test_load_settings_uses_safe_defaults_when_no_env_file_or_overrides(
    monkeypatch, tmp_path
) -> None:
    """Defaults should work without a local .env file or credentials."""
    monkeypatch.setattr(settings_module, "_ENV_FILE", tmp_path / ".env")
    for name in (
        "EASYCLI_BASE_URL",
        "EASYCLI_API_KEY",
        "DEFAULT_MODEL",
        "REQUEST_TIMEOUT",
        "HEALTH_TIMEOUT",
    ):
        monkeypatch.delenv(name, raising=False)

    configured = load_settings()

    assert configured.base_url == "http://localhost:8317/v1"
    assert configured.api_key == ""
    assert configured.model_id == "gemini-3.5-flash-lite"
    assert configured.request_timeout == 60.0
    assert configured.health_timeout == 10.0


def test_load_settings_prefers_environment_over_dotenv(monkeypatch, tmp_path) -> None:
    """Process environment values override .env values and are typed."""
    env_file = tmp_path / ".env"
    env_file.write_text(
        "EASYCLI_BASE_URL=http://dotenv.example/v1\n"
        "EASYCLI_API_KEY=dotenv-value\n"
        "DEFAULT_MODEL=dotenv-model\n"
        "REQUEST_TIMEOUT=20\n"
        "HEALTH_TIMEOUT=5\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(settings_module, "_ENV_FILE", env_file)
    monkeypatch.setenv("EASYCLI_BASE_URL", "http://environment.example/v1/")
    monkeypatch.setenv("EASYCLI_API_KEY", "environment-value")
    monkeypatch.setenv("DEFAULT_MODEL", "environment-model")
    monkeypatch.setenv("REQUEST_TIMEOUT", "45.5")
    monkeypatch.setenv("HEALTH_TIMEOUT", "12")

    configured = load_settings()

    assert configured.base_url == "http://environment.example/v1"
    assert configured.api_key == "environment-value"
    assert configured.model_id == "environment-model"
    assert configured.request_timeout == 45.5
    assert configured.health_timeout == 12.0
