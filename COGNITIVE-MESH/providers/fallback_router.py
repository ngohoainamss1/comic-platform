"""
Multi-Provider Fallback Router (`fallback_router.py`).
Automatically routes requests across multiple backup model providers when primary fails or hits rate limits.
"""

from __future__ import annotations

import httpx
import structlog
from typing import Any, Dict, List, Optional

logger = structlog.get_logger(__name__)


class FallbackRouter:
    """Manages primary and fallback model routing with automatic failover."""

    def __init__(self, primary_model: str = "gemini-3.5-flash-lite", fallback_models: Optional[List[str]] = None) -> None:
        self.primary_model = primary_model
        self.fallback_models = fallback_models or ["gemini-3-6-flash", "devin/glm-5-3-flash", "gpt-5.6-terra-max"]
        self.all_models = [primary_model] + self.fallback_models
        self._log = logger.bind(component="FallbackRouter")

    async def execute_with_fallback(self, client: httpx.AsyncClient, endpoint: str, headers: Dict[str, str], payload: Dict[str, Any]) -> Dict[str, Any]:
        """Execute HTTP request with automatic model failover on 429 or 5xx errors."""
        last_exception = None

        for idx, model in enumerate(self.all_models):
            payload["model"] = model
            try:
                self._log.info("fallback_router.attempt", model=model, attempt=idx+1)
                resp = await client.post(endpoint, headers=headers, json=payload)
                if resp.status_code in (429, 500, 502, 503, 504):
                    self._log.warning("fallback_router.failover_triggered", model=model, status=resp.status_code)
                    continue
                resp.raise_for_status()
                return resp.json()
            except Exception as e:
                last_exception = e
                self._log.warning("fallback_router.model_error", model=model, error=str(e))
                continue

        raise RuntimeError(f"All fallback models failed. Last error: {last_exception}")
