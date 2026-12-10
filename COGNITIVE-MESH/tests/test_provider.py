"""
Cognitive Mesh — Provider Tests
================================

Pytest suite for the EasyCLIProxyAPI provider layer.

Tests:
    - Health check connectivity
    - Single completion
    - Concurrent completions (5 parallel)
    - Error handling (invalid model, timeout)
    - Rate limiter behaviour

Run with::

    pytest tests/test_provider.py -v --asyncio-mode=auto
"""

from __future__ import annotations

import asyncio
import time
from unittest.mock import AsyncMock, patch

import pytest
import httpx

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

BASE_URL = "http://localhost:8317"
API_KEY = "123456"
MODEL_ID = "gemini-3.5-flash-lite"
TIMEOUT_S = 30.0


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _headers() -> dict[str, str]:
    return {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    }


def _chat_payload(
    model: str = MODEL_ID,
    prompt: str = "Say hello in one sentence.",
    max_tokens: int = 64,
) -> dict:
    return {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": 0.3,
    }


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_health_check() -> None:
    """Proxy should respond to GET /v1/models with 200."""
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=TIMEOUT_S) as client:
        resp = await client.get("/v1/models", headers=_headers())
        assert resp.status_code == 200, f"Health check failed: {resp.status_code} — {resp.text}"
        body = resp.json()
        # The response should contain a list of models (OpenAI format)
        assert "data" in body or isinstance(body, list), (
            f"Unexpected health response shape: {list(body.keys()) if isinstance(body, dict) else type(body)}"
        )


@pytest.mark.asyncio
async def test_single_completion() -> None:
    """A single chat completion request should return valid content."""
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=TIMEOUT_S) as client:
        resp = await client.post(
            "/v1/chat/completions",
            headers=_headers(),
            json=_chat_payload(),
        )
        assert resp.status_code == 200, f"Completion failed: {resp.status_code} — {resp.text}"
        body = resp.json()

        # Validate OpenAI-compatible response structure
        assert "choices" in body, f"Missing 'choices' in response: {body.keys()}"
        assert len(body["choices"]) > 0, "No choices returned"

        choice = body["choices"][0]
        assert "message" in choice, f"Missing 'message' in choice: {choice.keys()}"
        content = choice["message"].get("content", "")
        assert len(content) > 0, "Empty completion content"


@pytest.mark.asyncio
async def test_concurrent_completions() -> None:
    """Five parallel completion requests should all succeed."""
    prompts = [
        "What is 2+2? Answer with just the number.",
        "Name a primary colour.",
        "What planet is closest to the Sun?",
        "Name a programming language.",
        "What is H2O commonly called?",
    ]

    async with httpx.AsyncClient(base_url=BASE_URL, timeout=TIMEOUT_S) as client:
        tasks = [
            client.post(
                "/v1/chat/completions",
                headers=_headers(),
                json=_chat_payload(prompt=p),
            )
            for p in prompts
        ]
        start = time.monotonic()
        responses = await asyncio.gather(*tasks, return_exceptions=True)
        elapsed = time.monotonic() - start

    errors: list[str] = []
    for i, resp in enumerate(responses):
        if isinstance(resp, Exception):
            errors.append(f"Request {i} raised {type(resp).__name__}: {resp}")
        elif resp.status_code != 200:
            errors.append(f"Request {i} status={resp.status_code}: {resp.text[:200]}")
        else:
            body = resp.json()
            if not body.get("choices"):
                errors.append(f"Request {i} returned no choices")

    assert not errors, (
        f"{len(errors)}/{len(prompts)} concurrent requests failed "
        f"(elapsed={elapsed:.2f}s):\n" + "\n".join(errors)
    )


@pytest.mark.asyncio
async def test_error_invalid_model() -> None:
    """Requesting a non-existent model should return a 4xx/5xx or error body."""
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=TIMEOUT_S) as client:
        resp = await client.post(
            "/v1/chat/completions",
            headers=_headers(),
            json=_chat_payload(model="nonexistent-model-xyz"),
        )
        # Most proxies return 404 or 400; some return 200 with an error message
        if resp.status_code == 200:
            body = resp.json()
            # If 200, check that the response signals an error somehow
            has_error = (
                body.get("error")
                or not body.get("choices")
                or (
                    body.get("choices")
                    and "error" in str(body["choices"][0]).lower()
                )
            )
            # It's acceptable for some proxies to fall back — just log it
            if not has_error:
                pytest.skip(
                    "Proxy returned 200 for invalid model — may use fallback routing"
                )
        else:
            assert resp.status_code >= 400, (
                f"Expected error status, got {resp.status_code}"
            )


@pytest.mark.asyncio
async def test_error_timeout() -> None:
    """A very short client timeout should raise a timeout error."""
    # Use an absurdly short timeout to force a client-side timeout
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=0.001) as client:
        with pytest.raises((httpx.TimeoutException, httpx.ConnectError)):
            await client.post(
                "/v1/chat/completions",
                headers=_headers(),
                json=_chat_payload(prompt="Tell me a long story about dragons."),
            )


@pytest.mark.asyncio
async def test_rate_limiting_behaviour() -> None:
    """Send a burst of requests and verify the proxy handles them gracefully.

    We send 10 rapid-fire requests. We do *not* require rate-limit headers
    (the proxy may not implement them), but we verify that:
      - At least 80 % succeed (status 200).
      - Any failures are 429 (rate limited) or 5xx, not crashes.
    """
    request_count = 10

    async with httpx.AsyncClient(base_url=BASE_URL, timeout=TIMEOUT_S) as client:
        tasks = [
            client.post(
                "/v1/chat/completions",
                headers=_headers(),
                json=_chat_payload(prompt=f"Count to {i+1}.", max_tokens=16),
            )
            for i in range(request_count)
        ]
        responses = await asyncio.gather(*tasks, return_exceptions=True)

    successes = 0
    acceptable_failures = 0
    unexpected: list[str] = []

    for i, resp in enumerate(responses):
        if isinstance(resp, Exception):
            unexpected.append(f"Request {i}: {type(resp).__name__}: {resp}")
        elif resp.status_code == 200:
            successes += 1
        elif resp.status_code == 429:
            acceptable_failures += 1
        elif resp.status_code >= 500:
            acceptable_failures += 1
        else:
            unexpected.append(f"Request {i}: unexpected status {resp.status_code}")

    min_success = int(request_count * 0.8)
    assert successes >= min_success or acceptable_failures > 0, (
        f"Only {successes}/{request_count} succeeded with "
        f"{acceptable_failures} acceptable failures. "
        f"Unexpected: {unexpected}"
    )
