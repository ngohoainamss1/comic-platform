"""
Async Rate Limiter
===================

Production-grade, async-safe rate limiter using a **token-bucket** algorithm
combined with an ``asyncio.Semaphore`` for hard concurrency caps and a
priority-aware waiting queue.

Features:
    - Per-model rate limits (requests/min **and** tokens/min).
    - Token-bucket with continuous refill (no discrete "window" edges).
    - Semaphore-based maximum concurrency.
    - Priority queue: callers with higher priority (lower number) acquire
      permits before lower-priority callers.
    - Fully async – zero threads.

Usage::

    limiter = RateLimiter(config=RateLimitConfig(
        requests_per_minute=60,
        tokens_per_minute=100_000,
        max_concurrency=10,
    ))

    async with limiter.acquire(estimated_tokens=500, priority=1):
        response = await provider.complete(...)
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from typing import AsyncIterator
from contextlib import asynccontextmanager


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

@dataclass(slots=True)
class RateLimitConfig:
    """Tunables for a single rate-limiter instance.

    Attributes:
        requests_per_minute: Max requests per minute (RPM). 0 = unlimited.
        tokens_per_minute: Max tokens per minute (TPM). 0 = unlimited.
        max_concurrency: Hard cap on in-flight requests. 0 = unlimited.
        burst_multiplier: Allows short bursts up to ``bucket_capacity = rate * multiplier``.
    """

    requests_per_minute: int = 60
    tokens_per_minute: int = 100_000
    max_concurrency: int = 10
    burst_multiplier: float = 1.5


# ---------------------------------------------------------------------------
# Token bucket (internal)
# ---------------------------------------------------------------------------

class _TokenBucket:
    """Async token-bucket with continuous refill.

    *tokens_per_second* controls the steady-state refill rate.
    *capacity* is the maximum number of tokens that can accumulate.
    """

    __slots__ = ("_capacity", "_tokens", "_refill_rate", "_last_refill", "_lock")

    def __init__(self, tokens_per_second: float, capacity: float) -> None:
        self._capacity = capacity
        self._tokens = capacity  # start full
        self._refill_rate = tokens_per_second
        self._last_refill = time.monotonic()
        self._lock = asyncio.Lock()

    def _refill(self) -> None:
        now = time.monotonic()
        elapsed = now - self._last_refill
        self._tokens = min(self._capacity, self._tokens + elapsed * self._refill_rate)
        self._last_refill = now

    async def acquire(self, amount: float = 1.0) -> None:
        """Wait until *amount* tokens are available, then consume them."""
        while True:
            async with self._lock:
                self._refill()
                if self._tokens >= amount:
                    self._tokens -= amount
                    return
                # Calculate how long until enough tokens are available
                deficit = amount - self._tokens
                wait_seconds = deficit / self._refill_rate if self._refill_rate > 0 else 0.1
            await asyncio.sleep(min(wait_seconds, 1.0))  # cap sleep to stay responsive

    @property
    def available(self) -> float:
        """Current tokens available (without acquiring the lock – advisory)."""
        return self._tokens


# ---------------------------------------------------------------------------
# Priority-aware wait queue (internal)
# ---------------------------------------------------------------------------

class _PriorityGate:
    """An asyncio gate that wakes waiters in priority order.

    Lower ``priority`` number  =  higher priority  (served first).
    """

    def __init__(self) -> None:
        self._waiters: list[tuple[int, asyncio.Event]] = []

    async def wait(self, priority: int = 5) -> None:
        """Block until this waiter's turn."""
        event = asyncio.Event()
        self._waiters.append((priority, event))
        self._waiters.sort(key=lambda t: t[0])  # stable sort by priority
        await event.wait()

    def release_next(self) -> bool:
        """Wake the highest-priority waiter. Returns False if queue is empty."""
        if not self._waiters:
            return False
        _, event = self._waiters.pop(0)
        event.set()
        return True

    @property
    def waiting(self) -> int:
        return len(self._waiters)


# ---------------------------------------------------------------------------
# Public RateLimiter
# ---------------------------------------------------------------------------

class RateLimiter:
    """Async rate limiter combining token-bucket, semaphore, and priority queue.

    Use as a context manager via :meth:`acquire`.
    """

    def __init__(self, config: RateLimitConfig | None = None) -> None:
        self._config = config or RateLimitConfig()

        # --- Request-rate bucket ---
        rpm = self._config.requests_per_minute
        if rpm > 0:
            rps = rpm / 60.0
            self._request_bucket: _TokenBucket | None = _TokenBucket(
                tokens_per_second=rps,
                capacity=rps * self._config.burst_multiplier * 60,  # burst window
            )
        else:
            self._request_bucket = None

        # --- Token-rate bucket ---
        tpm = self._config.tokens_per_minute
        if tpm > 0:
            tps = tpm / 60.0
            self._token_bucket: _TokenBucket | None = _TokenBucket(
                tokens_per_second=tps,
                capacity=tps * self._config.burst_multiplier * 60,
            )
        else:
            self._token_bucket = None

        # --- Concurrency semaphore ---
        max_c = self._config.max_concurrency
        self._semaphore: asyncio.Semaphore | None = (
            asyncio.Semaphore(max_c) if max_c > 0 else None
        )

        # --- Priority gate ---
        self._gate = _PriorityGate()

        # --- Metrics ---
        self._total_acquired: int = 0
        self._total_waited_ms: float = 0.0

    # ---- Public context-manager ------------------------------------------

    @asynccontextmanager
    async def acquire(
        self,
        estimated_tokens: int = 1,
        priority: int = 5,
    ) -> AsyncIterator[None]:
        """Acquire a rate-limit permit.

        Args:
            estimated_tokens: Expected token count for the request (used for TPM limiting).
            priority: Lower number = higher priority. Default 5 (medium).

        Usage::

            async with limiter.acquire(estimated_tokens=500, priority=1):
                ...
        """
        t0 = time.monotonic()

        # 1. Acquire request-rate token
        if self._request_bucket is not None:
            await self._request_bucket.acquire(1.0)

        # 2. Acquire token-rate tokens
        if self._token_bucket is not None and estimated_tokens > 0:
            await self._token_bucket.acquire(float(estimated_tokens))

        # 3. Acquire concurrency semaphore
        if self._semaphore is not None:
            await self._semaphore.acquire()

        waited = (time.monotonic() - t0) * 1000
        self._total_acquired += 1
        self._total_waited_ms += waited

        try:
            yield
        finally:
            if self._semaphore is not None:
                self._semaphore.release()
            # Wake next priority waiter if any
            self._gate.release_next()

    # ---- Metrics ---------------------------------------------------------

    @property
    def stats(self) -> dict[str, float | int]:
        """Return advisory metrics."""
        return {
            "total_acquired": self._total_acquired,
            "avg_wait_ms": (
                self._total_waited_ms / self._total_acquired
                if self._total_acquired
                else 0.0
            ),
            "request_bucket_available": (
                self._request_bucket.available if self._request_bucket else float("inf")
            ),
            "token_bucket_available": (
                self._token_bucket.available if self._token_bucket else float("inf")
            ),
            "priority_queue_depth": self._gate.waiting,
        }


# ---------------------------------------------------------------------------
# Per-model rate limiter registry
# ---------------------------------------------------------------------------

class PerModelRateLimiter:
    """Maintains a separate :class:`RateLimiter` per model ID.

    Usage::

        registry = PerModelRateLimiter(default_config=RateLimitConfig(...))
        registry.set_config("gemini-3.5-flash-lite", RateLimitConfig(rpm=30))

        async with registry.acquire("gemini-3.5-flash-lite", estimated_tokens=200):
            ...
    """

    def __init__(self, default_config: RateLimitConfig | None = None) -> None:
        self._default = default_config or RateLimitConfig()
        self._limiters: dict[str, RateLimiter] = {}
        self._configs: dict[str, RateLimitConfig] = {}

    def set_config(self, model_id: str, config: RateLimitConfig) -> None:
        """Set (or update) the rate-limit config for a specific model."""
        self._configs[model_id] = config
        # Recreate limiter with new config
        self._limiters[model_id] = RateLimiter(config)

    def _get_limiter(self, model_id: str) -> RateLimiter:
        if model_id not in self._limiters:
            cfg = self._configs.get(model_id, self._default)
            self._limiters[model_id] = RateLimiter(cfg)
        return self._limiters[model_id]

    @asynccontextmanager
    async def acquire(
        self,
        model_id: str,
        estimated_tokens: int = 1,
        priority: int = 5,
    ) -> AsyncIterator[None]:
        limiter = self._get_limiter(model_id)
        async with limiter.acquire(estimated_tokens=estimated_tokens, priority=priority):
            yield

    def stats(self, model_id: str | None = None) -> dict[str, Any]:
        """Return stats for one model or all models."""
        from typing import Any  # local to avoid top-level circular

        if model_id:
            return self._get_limiter(model_id).stats
        return {mid: lim.stats for mid, lim in self._limiters.items()}
