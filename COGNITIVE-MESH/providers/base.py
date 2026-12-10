"""
Base Model Provider
====================

Abstract base class defining the interface for all LLM provider adapters.
Every concrete provider (EasyCLI, OpenAI, Anthropic, etc.) must implement
this interface, guaranteeing a uniform API across the entire Cognitive Mesh.

Dataclasses:
    - UsageInfo: Token usage breakdown for a single request.
    - ModelResponse: Standardized response envelope from any provider.
"""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, AsyncIterator


# ---------------------------------------------------------------------------
# Response dataclasses
# ---------------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class UsageInfo:
    """Token usage breakdown for a single LLM request."""

    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> UsageInfo:
        """Build from an OpenAI-style usage dict (tolerant of missing keys)."""
        if not data:
            return cls()
        return cls(
            prompt_tokens=data.get("prompt_tokens", 0),
            completion_tokens=data.get("completion_tokens", 0),
            total_tokens=data.get("total_tokens", 0),
        )


@dataclass(frozen=True, slots=True)
class ModelResponse:
    """Standardized response envelope from any LLM provider.

    Attributes:
        content: The generated text content.
        model: Model identifier that actually serviced the request.
        usage: Token usage breakdown.
        finish_reason: Why the model stopped generating (stop, length, etc.).
        latency_ms: Wall-clock latency of the request in milliseconds.
        raw_response: Full upstream JSON for debugging / auditing.
    """

    content: str
    model: str
    usage: UsageInfo
    finish_reason: str
    latency_ms: float
    raw_response: dict[str, Any] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Abstract base provider
# ---------------------------------------------------------------------------

class BaseModelProvider(ABC):
    """Abstract interface every model provider must implement.

    Concrete subclasses handle transport, auth, retries, and error mapping
    while presenting a clean async API to the rest of Cognitive Mesh.
    """

    # ------------------------------------------------------------------
    # Core completion
    # ------------------------------------------------------------------

    @abstractmethod
    async def complete(
        self,
        messages: list[dict[str, str]],
        *,
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        response_format: dict[str, Any] | None = None,
    ) -> ModelResponse:
        """Send a chat-completion request and return a ModelResponse.

        Args:
            messages: OpenAI-style list of ``{"role": ..., "content": ...}``.
            model: Model ID override; providers should fall back to their default.
            temperature: Sampling temperature.
            max_tokens: Maximum tokens to generate.
            response_format: Optional response-format spec (e.g. ``{"type": "json_object"}``).

        Returns:
            A fully populated ``ModelResponse``.

        Raises:
            ProviderError: On non-retryable errors.
            ProviderTimeoutError: On timeout.
        """

    @abstractmethod
    async def complete_structured(
        self,
        messages: list[dict[str, str]],
        *,
        model: str | None = None,
        output_schema: dict[str, Any],
    ) -> dict[str, Any]:
        """Request a JSON response conforming to *output_schema*.

        This is a convenience wrapper that instructs the model to reply in
        JSON matching the given JSON-Schema, parses the result, and returns
        the parsed dict.

        Args:
            messages: Chat messages.
            model: Model ID override.
            output_schema: JSON-Schema the response must conform to.

        Returns:
            Parsed JSON dict.

        Raises:
            ProviderError: On non-retryable or parsing errors.
        """

    # ------------------------------------------------------------------
    # Streaming
    # ------------------------------------------------------------------

    @abstractmethod
    async def complete_stream(
        self,
        messages: list[dict[str, str]],
        *,
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> AsyncIterator[str]:
        """Yield content chunks as they arrive from the model.

        Implementations should yield only the delta text, not full JSON.

        Args:
            messages: Chat messages.
            model: Model ID override.
            temperature: Sampling temperature.
            max_tokens: Maximum tokens to generate.

        Yields:
            Text chunks.
        """
        # Make the method an async generator at the type level.
        yield ""  # pragma: no cover – required for typing

    # ------------------------------------------------------------------
    # Health & introspection
    # ------------------------------------------------------------------

    @abstractmethod
    async def health_check(self) -> bool:
        """Return True if the provider endpoint is reachable and healthy."""

    @abstractmethod
    async def list_models(self) -> list[str]:
        """Return the model IDs available through this provider."""

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    async def close(self) -> None:
        """Release any held resources (connection pools, etc.).

        Subclasses should override if they manage resources.
        """

    async def __aenter__(self) -> BaseModelProvider:
        return self

    async def __aexit__(self, *exc: Any) -> None:
        await self.close()


# ---------------------------------------------------------------------------
# Provider-layer exceptions
# ---------------------------------------------------------------------------

class ProviderError(Exception):
    """Base exception for provider errors."""

    def __init__(self, message: str, *, retryable: bool = False, status_code: int | None = None) -> None:
        super().__init__(message)
        self.retryable = retryable
        self.status_code = status_code


class ProviderTimeoutError(ProviderError):
    """The upstream provider did not respond in time."""

    def __init__(self, message: str = "Request timed out") -> None:
        super().__init__(message, retryable=True)


class ProviderRateLimitError(ProviderError):
    """The upstream provider returned a rate-limit error (429)."""

    def __init__(self, message: str = "Rate limited", retry_after: float | None = None) -> None:
        super().__init__(message, retryable=True, status_code=429)
        self.retry_after = retry_after


class CircuitOpenError(ProviderError):
    """The circuit breaker is open; requests are being short-circuited."""

    def __init__(self, message: str = "Circuit breaker is open") -> None:
        super().__init__(message, retryable=False)
