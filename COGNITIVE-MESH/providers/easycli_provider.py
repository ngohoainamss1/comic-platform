"""
EasyCLI Provider
=================

Concrete :class:`BaseModelProvider` implementation targeting the
**EasyCLIProxyAPI** (OpenAI-compatible endpoint at ``http://localhost:8317/v1``).

Features:
    - Connection pooling via ``aiohttp.ClientSession``.
    - Exponential-backoff retry with jitter (``tenacity``).
    - Circuit-breaker pattern (closed → open → half-open → closed).
    - Structured logging via ``structlog``.
    - Token-usage tracking (cumulative counters).
    - Configurable timeouts per request phase.
    - Integrated async rate limiting (token-bucket + semaphore).
    - Streaming support via server-sent events (SSE).
    - Proper error classification (retryable vs. non-retryable).
"""

from __future__ import annotations

import asyncio
import json
import time
from dataclasses import dataclass, field
from typing import Any, AsyncIterator

import aiohttp
import structlog
from tenacity import (
    AsyncRetrying,
    RetryError,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential_jitter,
)

from providers.base import (
    BaseModelProvider,
    CircuitOpenError,
    ModelResponse,
    ProviderError,
    ProviderRateLimitError,
    ProviderTimeoutError,
    UsageInfo,
)
from providers.rate_limiter import RateLimiter, RateLimitConfig

logger = structlog.get_logger("cognitive_mesh.providers.easycli")


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

@dataclass(slots=True)
class EasyCLIConfig:
    """All tunables for the EasyCLI provider.

    Attributes:
        base_url: Root URL of the EasyCLIProxyAPI (no trailing slash).
        api_key: Bearer token / API key.
        default_model: Model ID used when caller does not specify one.
        connect_timeout: Seconds to wait for TCP connection.
        read_timeout: Seconds to wait for body data.
        total_timeout: Hard upper bound on a single request.
        max_retries: Maximum retry attempts (including the first try).
        retry_base_wait: Base wait for exponential backoff (seconds).
        retry_max_wait: Ceiling for backoff (seconds).
        circuit_failure_threshold: Consecutive failures to trip the breaker.
        circuit_recovery_timeout: Seconds before half-open probe.
        rate_limit: Optional rate-limit config; *None* → no limiting.
    """

    base_url: str = "http://localhost:8317/v1"
    api_key: str = "123456"
    default_model: str = "gemini-3.5-flash-lite"
    connect_timeout: float = 10.0
    read_timeout: float = 120.0
    total_timeout: float = 180.0
    max_retries: int = 3
    retry_base_wait: float = 1.0
    retry_max_wait: float = 30.0
    circuit_failure_threshold: int = 5
    circuit_recovery_timeout: float = 30.0
    rate_limit: RateLimitConfig | None = None


# ---------------------------------------------------------------------------
# Circuit breaker (internal)
# ---------------------------------------------------------------------------

class _CircuitState:
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class _CircuitBreaker:
    """Simple async circuit breaker.

    Lifecycle: CLOSED  →(failures ≥ threshold)→  OPEN
               OPEN    →(cooldown elapsed)→      HALF_OPEN
               HALF_OPEN →(success)→              CLOSED
               HALF_OPEN →(failure)→              OPEN
    """

    __slots__ = (
        "_failure_threshold",
        "_recovery_timeout",
        "_state",
        "_failure_count",
        "_last_failure_time",
        "_lock",
    )

    def __init__(self, failure_threshold: int, recovery_timeout: float) -> None:
        self._failure_threshold = failure_threshold
        self._recovery_timeout = recovery_timeout
        self._state = _CircuitState.CLOSED
        self._failure_count = 0
        self._last_failure_time: float = 0.0
        self._lock = asyncio.Lock()

    @property
    def state(self) -> str:
        return self._state

    async def check(self) -> None:
        """Raise :class:`CircuitOpenError` if the circuit is OPEN (and not yet cooled down)."""
        async with self._lock:
            if self._state == _CircuitState.CLOSED:
                return
            if self._state == _CircuitState.OPEN:
                elapsed = time.monotonic() - self._last_failure_time
                if elapsed >= self._recovery_timeout:
                    self._state = _CircuitState.HALF_OPEN
                    logger.info("circuit_breaker.half_open", elapsed=elapsed)
                    return  # allow one probe request
                raise CircuitOpenError(
                    f"Circuit open – {self._recovery_timeout - elapsed:.1f}s until probe"
                )
            # HALF_OPEN – let exactly one request through
            return

    async def record_success(self) -> None:
        async with self._lock:
            if self._state == _CircuitState.HALF_OPEN:
                logger.info("circuit_breaker.closed", reason="half_open_success")
            self._failure_count = 0
            self._state = _CircuitState.CLOSED

    async def record_failure(self) -> None:
        async with self._lock:
            self._failure_count += 1
            self._last_failure_time = time.monotonic()
            if self._state == _CircuitState.HALF_OPEN:
                self._state = _CircuitState.OPEN
                logger.warning("circuit_breaker.open", reason="half_open_failure")
            elif self._failure_count >= self._failure_threshold:
                self._state = _CircuitState.OPEN
                logger.warning(
                    "circuit_breaker.open",
                    failures=self._failure_count,
                    threshold=self._failure_threshold,
                )


# ---------------------------------------------------------------------------
# Token usage tracker (internal)
# ---------------------------------------------------------------------------

class _UsageTracker:
    """Cumulative, thread-safe token-usage counters."""

    __slots__ = ("prompt_tokens", "completion_tokens", "total_tokens", "request_count", "_lock")

    def __init__(self) -> None:
        self.prompt_tokens: int = 0
        self.completion_tokens: int = 0
        self.total_tokens: int = 0
        self.request_count: int = 0
        self._lock = asyncio.Lock()

    async def record(self, usage: UsageInfo) -> None:
        async with self._lock:
            self.prompt_tokens += usage.prompt_tokens
            self.completion_tokens += usage.completion_tokens
            self.total_tokens += usage.total_tokens
            self.request_count += 1

    @property
    def snapshot(self) -> dict[str, int]:
        return {
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.total_tokens,
            "request_count": self.request_count,
        }


# ---------------------------------------------------------------------------
# Helper – classify HTTP errors
# ---------------------------------------------------------------------------

def _is_retryable_status(status: int) -> bool:
    """Return True for HTTP statuses that warrant a retry."""
    return status in {408, 429, 500, 502, 503, 504}


def _is_retryable_exception(exc: BaseException) -> bool:
    """Tenacity retry predicate."""
    if isinstance(exc, ProviderError):
        return exc.retryable
    if isinstance(exc, (aiohttp.ClientError, asyncio.TimeoutError)):
        return True
    return False


# ---------------------------------------------------------------------------
# EasyCLIProvider
# ---------------------------------------------------------------------------

class EasyCLIProvider(BaseModelProvider):
    """Production-grade async provider for EasyCLIProxyAPI.

    Instantiate via the async context-manager protocol::

        async with EasyCLIProvider(config) as provider:
            resp = await provider.complete([{"role": "user", "content": "Hi"}])
    """

    def __init__(self, config: EasyCLIConfig | None = None) -> None:
        self._cfg = config or EasyCLIConfig()
        self._session: aiohttp.ClientSession | None = None
        self._breaker = _CircuitBreaker(
            failure_threshold=self._cfg.circuit_failure_threshold,
            recovery_timeout=self._cfg.circuit_recovery_timeout,
        )
        self._usage = _UsageTracker()
        self._rate_limiter: RateLimiter | None = (
            RateLimiter(self._cfg.rate_limit) if self._cfg.rate_limit else None
        )

    # ---- Lifecycle -------------------------------------------------------

    async def _ensure_session(self) -> aiohttp.ClientSession:
        """Lazily create the shared ``aiohttp.ClientSession``."""
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(
                connect=self._cfg.connect_timeout,
                sock_read=self._cfg.read_timeout,
                total=self._cfg.total_timeout,
            )
            self._session = aiohttp.ClientSession(
                base_url=self._cfg.base_url,
                timeout=timeout,
                headers={
                    "Authorization": f"Bearer {self._cfg.api_key}",
                    "Content-Type": "application/json",
                },
                # Keep-alive pooling is aiohttp's default behaviour.
                connector=aiohttp.TCPConnector(limit=20, keepalive_timeout=60),
            )
        return self._session

    async def close(self) -> None:
        """Shut down the HTTP connection pool."""
        if self._session and not self._session.closed:
            await self._session.close()
            # Allow underlying SSL transport to finish (Python 3.12 race).
            await asyncio.sleep(0.1)

    # ---- Internal request helpers ----------------------------------------

    def _build_payload(
        self,
        messages: list[dict[str, str]],
        *,
        model: str | None,
        temperature: float,
        max_tokens: int,
        response_format: dict[str, Any] | None = None,
        stream: bool = False,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "model": model or self._cfg.default_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": stream,
        }
        if response_format is not None:
            payload["response_format"] = response_format
        return payload

    async def _raw_request(
        self,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        """Fire a single POST to ``/chat/completions`` and return parsed JSON.

        Raises typed provider errors based on HTTP status codes.
        """
        session = await self._ensure_session()
        log = logger.bind(model=payload.get("model"))

        t0 = time.monotonic()
        try:
            async with session.post("/chat/completions", json=payload) as resp:
                body = await resp.text()
                latency = (time.monotonic() - t0) * 1000
                log.debug(
                    "http_response",
                    status=resp.status,
                    latency_ms=round(latency, 1),
                    body_len=len(body),
                )

                if resp.status == 429:
                    retry_after = resp.headers.get("Retry-After")
                    raise ProviderRateLimitError(
                        f"Rate limited (429): {body[:200]}",
                        retry_after=float(retry_after) if retry_after else None,
                    )

                if resp.status >= 400:
                    retryable = _is_retryable_status(resp.status)
                    raise ProviderError(
                        f"HTTP {resp.status}: {body[:300]}",
                        retryable=retryable,
                        status_code=resp.status,
                    )

                try:
                    data: dict[str, Any] = json.loads(body)
                except json.JSONDecodeError as exc:
                    raise ProviderError(
                        f"Invalid JSON from provider: {exc}",
                        retryable=False,
                    ) from exc

                return data

        except asyncio.TimeoutError as exc:
            raise ProviderTimeoutError("Request to EasyCLIProxyAPI timed out") from exc
        except aiohttp.ClientError as exc:
            raise ProviderError(
                f"Connection error: {exc}",
                retryable=True,
            ) from exc

    async def _request_with_retry(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Wrap ``_raw_request`` with circuit-breaker + tenacity retries."""
        # Circuit breaker gate
        await self._breaker.check()

        log = logger.bind(model=payload.get("model"))

        try:
            async for attempt in AsyncRetrying(
                retry=retry_if_exception(_is_retryable_exception),
                stop=stop_after_attempt(self._cfg.max_retries),
                wait=wait_exponential_jitter(
                    initial=self._cfg.retry_base_wait,
                    max=self._cfg.retry_max_wait,
                    jitter=2,
                ),
                reraise=True,
            ):
                with attempt:
                    log.debug("attempt", number=attempt.retry_state.attempt_number)
                    result = await self._raw_request(payload)
                    await self._breaker.record_success()
                    return result
        except RetryError as exc:
            await self._breaker.record_failure()
            cause = exc.last_attempt.exception()
            if cause:
                raise cause from exc
            raise ProviderError("All retries exhausted", retryable=False) from exc
        except ProviderError:
            await self._breaker.record_failure()
            raise

        # Unreachable, but keeps mypy happy.
        raise ProviderError("Unexpected control flow", retryable=False)  # pragma: no cover

    def _parse_response(self, data: dict[str, Any], latency_ms: float) -> ModelResponse:
        """Convert raw OpenAI-style JSON into a ``ModelResponse``."""
        choices = data.get("choices", [])
        if not choices:
            raise ProviderError("Empty choices array in response", retryable=False)

        choice = choices[0]
        message = choice.get("message", {})
        content = message.get("content", "")
        finish_reason = choice.get("finish_reason", "unknown")
        model = data.get("model", "unknown")
        usage = UsageInfo.from_dict(data.get("usage"))

        return ModelResponse(
            content=content,
            model=model,
            usage=usage,
            finish_reason=finish_reason,
            latency_ms=latency_ms,
            raw_response=data,
        )

    # ---- Public API: complete --------------------------------------------

    async def complete(
        self,
        messages: list[dict[str, str]],
        *,
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        response_format: dict[str, Any] | None = None,
    ) -> ModelResponse:
        """Send a chat completion request with full retry / circuit-breaker protection."""
        payload = self._build_payload(
            messages,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            response_format=response_format,
        )

        log = logger.bind(model=payload["model"], msg_count=len(messages))
        log.info("complete.start")

        t0 = time.monotonic()

        if self._rate_limiter:
            async with self._rate_limiter.acquire(estimated_tokens=max_tokens):
                data = await self._request_with_retry(payload)
        else:
            data = await self._request_with_retry(payload)

        latency_ms = (time.monotonic() - t0) * 1000
        response = self._parse_response(data, latency_ms)

        await self._usage.record(response.usage)

        log.info(
            "complete.done",
            latency_ms=round(latency_ms, 1),
            tokens=response.usage.total_tokens,
            finish=response.finish_reason,
        )
        return response

    # ---- Public API: complete_structured ---------------------------------

    async def complete_structured(
        self,
        messages: list[dict[str, str]],
        *,
        model: str | None = None,
        output_schema: dict[str, Any],
    ) -> dict[str, Any]:
        """Request a JSON response matching *output_schema*."""
        # Build a system-level instruction asking for JSON conforming to the schema.
        schema_instruction = (
            "You MUST respond with valid JSON that conforms to this JSON Schema:\n"
            f"```json\n{json.dumps(output_schema, indent=2)}\n```\n"
            "Do NOT include any text outside the JSON object."
        )

        augmented: list[dict[str, str]] = [
            {"role": "system", "content": schema_instruction},
            *messages,
        ]

        response = await self.complete(
            augmented,
            model=model,
            temperature=0.2,  # lower temp for structured output
            max_tokens=4096,
            response_format={"type": "json_object"},
        )

        # Parse + validate
        content = response.content.strip()
        # Strip markdown fences if the model wraps them
        if content.startswith("```"):
            lines = content.splitlines()
            # Remove first and last fence lines
            lines = [l for l in lines if not l.strip().startswith("```")]
            content = "\n".join(lines)

        try:
            parsed: dict[str, Any] = json.loads(content)
        except json.JSONDecodeError as exc:
            raise ProviderError(
                f"Model returned invalid JSON: {exc}\nContent: {content[:500]}",
                retryable=False,
            ) from exc

        return parsed

    # ---- Public API: complete_stream -------------------------------------

    async def complete_stream(
        self,
        messages: list[dict[str, str]],
        *,
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> AsyncIterator[str]:
        """Yield content-delta chunks via SSE streaming."""
        payload = self._build_payload(
            messages,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=True,
        )

        await self._breaker.check()

        session = await self._ensure_session()
        log = logger.bind(model=payload["model"])
        log.info("stream.start")

        t0 = time.monotonic()

        if self._rate_limiter:
            await self._rate_limiter.acquire(estimated_tokens=max_tokens).__aenter__()  # type: ignore[union-attr]

        try:
            async with session.post("/chat/completions", json=payload) as resp:
                if resp.status >= 400:
                    body = await resp.text()
                    raise ProviderError(
                        f"HTTP {resp.status}: {body[:300]}",
                        retryable=_is_retryable_status(resp.status),
                        status_code=resp.status,
                    )

                total_content = ""
                async for line in resp.content:
                    decoded = line.decode("utf-8", errors="replace").strip()
                    if not decoded or not decoded.startswith("data:"):
                        continue
                    data_str = decoded[5:].strip()
                    if data_str == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data_str)
                    except json.JSONDecodeError:
                        continue

                    choices = chunk.get("choices", [])
                    if not choices:
                        continue
                    delta = choices[0].get("delta", {})
                    text = delta.get("content", "")
                    if text:
                        total_content += text
                        yield text

                latency_ms = (time.monotonic() - t0) * 1000
                await self._breaker.record_success()
                log.info(
                    "stream.done",
                    latency_ms=round(latency_ms, 1),
                    chars=len(total_content),
                )
        except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
            await self._breaker.record_failure()
            raise ProviderError(f"Stream error: {exc}", retryable=True) from exc

    # ---- Public API: health_check ----------------------------------------

    async def health_check(self) -> bool:
        """Ping the provider and return True if it responds with model list."""
        try:
            models = await self.list_models()
            return len(models) > 0
        except Exception as exc:
            logger.warning("health_check.failed", error=str(exc))
            return False

    # ---- Public API: list_models -----------------------------------------

    async def list_models(self) -> list[str]:
        """Fetch available models from ``/models``."""
        session = await self._ensure_session()
        try:
            async with session.get("/models") as resp:
                if resp.status != 200:
                    raise ProviderError(
                        f"Failed to list models: HTTP {resp.status}",
                        retryable=False,
                        status_code=resp.status,
                    )
                data = await resp.json()
                models_list = data.get("data", [])
                return [m.get("id", "unknown") for m in models_list]
        except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
            raise ProviderError(f"Connection error listing models: {exc}", retryable=True) from exc

    # ---- Metrics / introspection -----------------------------------------

    @property
    def usage_snapshot(self) -> dict[str, int]:
        """Return cumulative token-usage counters."""
        return self._usage.snapshot

    @property
    def circuit_state(self) -> str:
        """Return the current circuit-breaker state."""
        return self._breaker.state

    @property
    def rate_limiter_stats(self) -> dict[str, Any] | None:
        """Return rate-limiter metrics, or None if no limiter is configured."""
        return self._rate_limiter.stats if self._rate_limiter else None
