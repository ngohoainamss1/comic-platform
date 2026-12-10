"""
Cognitive Mesh Providers Package
================================

Provider/adapter layer for connecting to LLM backends.
Primary backend: EasyCLIProxyAPI (OpenAI-compatible).

Exports:
    - BaseModelProvider: Abstract base for all providers
    - ModelResponse, UsageInfo: Response dataclasses
    - EasyCLIProvider: Concrete provider for EasyCLIProxyAPI
    - ModelRouter, ModelProfile: Request routing and model config
    - RateLimiter, RateLimitConfig: Async rate limiting
"""

from providers.base import BaseModelProvider, ModelResponse, UsageInfo
from providers.easycli_provider import EasyCLIProvider
from providers.model_router import ModelRouter, ModelProfile
from providers.rate_limiter import RateLimiter, RateLimitConfig

__all__ = [
    # Base
    "BaseModelProvider",
    "ModelResponse",
    "UsageInfo",
    # Provider
    "EasyCLIProvider",
    # Router
    "ModelRouter",
    "ModelProfile",
    # Rate Limiter
    "RateLimiter",
    "RateLimitConfig",
]
