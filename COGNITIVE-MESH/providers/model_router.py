"""
Model Router
==============

Routes LLM requests to the appropriate provider and model based on:

- **Agent role** – different agents can use different models.
- **Fallback chains** – if the primary model fails, try the next in the chain.
- **Configuration** – loaded from a ``models.yaml`` file.

Tracks per-model statistics (success rate, average latency, total tokens).
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import structlog
import yaml

from providers.base import (
    BaseModelProvider,
    ModelResponse,
    ProviderError,
)

logger = structlog.get_logger("cognitive_mesh.providers.router")


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass(slots=True)
class ModelProfile:
    """Configuration profile for a single model.

    Attributes:
        model_id: The model identifier (e.g. ``"gemini-3.5-flash-lite"``).
        provider: Name of the provider that serves this model.
        temperature: Default sampling temperature.
        max_tokens: Default maximum generation tokens.
        supports_structured_output: Whether the model can reliably produce JSON.
        cost_per_1k_tokens: Estimated cost for billing/budgeting (USD per 1 K tokens).
    """

    model_id: str
    provider: str = "easycli"
    temperature: float = 0.7
    max_tokens: int = 4096
    supports_structured_output: bool = True
    cost_per_1k_tokens: float = 0.0


@dataclass
class _ModelStats:
    """Mutable per-model statistics (internal)."""

    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    total_tokens: int = 0
    total_latency_ms: float = 0.0
    _lock: asyncio.Lock = field(default_factory=asyncio.Lock, repr=False)

    @property
    def success_rate(self) -> float:
        return (
            self.successful_requests / self.total_requests
            if self.total_requests
            else 1.0
        )

    @property
    def avg_latency_ms(self) -> float:
        return (
            self.total_latency_ms / self.successful_requests
            if self.successful_requests
            else 0.0
        )

    async def record_success(self, latency_ms: float, tokens: int) -> None:
        async with self._lock:
            self.total_requests += 1
            self.successful_requests += 1
            self.total_latency_ms += latency_ms
            self.total_tokens += tokens

    async def record_failure(self) -> None:
        async with self._lock:
            self.total_requests += 1
            self.failed_requests += 1

    def snapshot(self) -> dict[str, Any]:
        return {
            "total_requests": self.total_requests,
            "successful_requests": self.successful_requests,
            "failed_requests": self.failed_requests,
            "success_rate": round(self.success_rate, 4),
            "avg_latency_ms": round(self.avg_latency_ms, 1),
            "total_tokens": self.total_tokens,
        }


# ---------------------------------------------------------------------------
# Route config
# ---------------------------------------------------------------------------

@dataclass(slots=True)
class RouteConfig:
    """Mapping from an agent role to an ordered list of model IDs (fallback chain)."""

    role: str
    models: list[str] = field(default_factory=list)
    temperature_override: float | None = None
    max_tokens_override: int | None = None


# ---------------------------------------------------------------------------
# ModelRouter
# ---------------------------------------------------------------------------

class ModelRouter:
    """Central request router with per-role routing and fallback chains.

    Usage::

        router = ModelRouter.from_yaml("config/models.yaml")
        router.register_provider("easycli", provider_instance)

        response = await router.route(
            messages=[{"role": "user", "content": "Hello"}],
            agent_role="planner",
        )
    """

    def __init__(self) -> None:
        self._providers: dict[str, BaseModelProvider] = {}
        self._profiles: dict[str, ModelProfile] = {}
        self._routes: dict[str, RouteConfig] = {}
        self._default_chain: list[str] = []
        self._stats: dict[str, _ModelStats] = {}

    # ---- Construction helpers --------------------------------------------

    @classmethod
    def from_yaml(cls, path: str | Path) -> ModelRouter:
        """Build a ModelRouter from a ``models.yaml`` configuration file.

        Supports two YAML layouts:

        **Layout A** (simple ``models`` + ``routes``)::

            models:
              gemini-3.5-flash-lite:
                provider: easycli
                temperature: 0.7
                max_tokens: 4096

            routes:
              default: [gemini-3.5-flash-lite]
              planner: [gemini-3.5-flash-lite]

        **Layout B** (existing Cognitive-Mesh ``profiles`` format)::

            default_model: "gemini-3.5-flash-lite"
            profiles:
              quick:
                model: "gemini-3.5-flash-lite"
                temperature: 0.7
                max_tokens: 2048
              normal: ...
            agent_token_overrides:
              planner: { quick: 1024, normal: 3072, ... }

        Args:
            path: Filesystem path to the YAML file.

        Returns:
            Configured ``ModelRouter``.
        """
        path = Path(path)
        if not path.exists():
            logger.warning("models_yaml.not_found", path=str(path))
            return cls._build_defaults()

        with open(path, "r", encoding="utf-8") as fh:
            raw = yaml.safe_load(fh) or {}

        router = cls()

        # ---- Detect layout ----
        if "profiles" in raw:
            # Layout B: existing Cognitive-Mesh config
            router._load_layout_b(raw)
        else:
            # Layout A: simple models + routes
            router._load_layout_a(raw)

        # Ensure a default chain exists
        if not router._default_chain and router._profiles:
            router._default_chain = [next(iter(router._profiles))]

        logger.info(
            "router.loaded",
            models=list(router._profiles.keys()),
            roles=list(router._routes.keys()),
            default_chain=router._default_chain,
        )
        return router

    def _load_layout_a(self, raw: dict[str, Any]) -> None:
        """Load simple ``models`` + ``routes`` YAML layout."""
        for model_id, attrs in raw.get("models", {}).items():
            profile = ModelProfile(
                model_id=model_id,
                provider=attrs.get("provider", "easycli"),
                temperature=attrs.get("temperature", 0.7),
                max_tokens=attrs.get("max_tokens", 4096),
                supports_structured_output=attrs.get("supports_structured_output", True),
                cost_per_1k_tokens=attrs.get("cost_per_1k_tokens", 0.0),
            )
            self.register_profile(profile)

        for role, model_list in raw.get("routes", {}).items():
            if isinstance(model_list, str):
                model_list = [model_list]
            if role == "default":
                self._default_chain = model_list
            else:
                self._routes[role] = RouteConfig(role=role, models=model_list)

    def _load_layout_b(self, raw: dict[str, Any]) -> None:
        """Load the existing Cognitive-Mesh ``profiles``-based YAML layout.

        Extracts unique model IDs from all profiles, registers them,
        and maps agent roles from ``agent_token_overrides`` to default-model chains.
        """
        default_model = raw.get("default_model", "gemini-3.5-flash-lite")

        # Collect unique model IDs from profiles and build profiles
        seen_models: set[str] = set()
        profiles_section = raw.get("profiles", {})
        for _mode_name, mode_attrs in profiles_section.items():
            mid = mode_attrs.get("model", default_model)
            if mid not in seen_models:
                seen_models.add(mid)
                self.register_profile(ModelProfile(
                    model_id=mid,
                    provider="easycli",
                    temperature=mode_attrs.get("temperature", 0.7),
                    max_tokens=mode_attrs.get("max_tokens", 4096),
                    supports_structured_output=True,
                    cost_per_1k_tokens=0.0,
                ))

        # Ensure the default model is registered
        if default_model not in self._profiles:
            self.register_profile(ModelProfile(model_id=default_model, provider="easycli"))

        self._default_chain = [default_model]

        # Map agent roles from agent_token_overrides → routes (each gets the default model)
        for role in raw.get("agent_token_overrides", {}):
            self._routes[role] = RouteConfig(role=role, models=[default_model])

        # Store the full profiles config for later use by reasoning-mode selection
        self._reasoning_profiles = profiles_section
        self._agent_token_overrides = raw.get("agent_token_overrides", {})
        self._agent_temp_overrides = raw.get("agent_temperature_overrides", {})

    @classmethod
    def _build_defaults(cls) -> ModelRouter:
        """Construct a minimal router with the default EasyCLI model."""
        router = cls()
        default = ModelProfile(
            model_id="gemini-3.5-flash-lite",
            provider="easycli",
        )
        router.register_profile(default)
        router._default_chain = [default.model_id]
        logger.info("router.defaults_loaded", model=default.model_id)
        return router

    # ---- Registration ----------------------------------------------------

    def register_provider(self, name: str, provider: BaseModelProvider) -> None:
        """Register a concrete provider instance under *name*."""
        self._providers[name] = provider
        logger.info("router.provider_registered", name=name)

    def register_profile(self, profile: ModelProfile) -> None:
        """Register (or update) a model profile."""
        self._profiles[profile.model_id] = profile
        if profile.model_id not in self._stats:
            self._stats[profile.model_id] = _ModelStats()

    def register_route(self, role: str, model_ids: list[str]) -> None:
        """Register a role → fallback-chain mapping."""
        self._routes[role] = RouteConfig(role=role, models=model_ids)

    # ---- Routing ---------------------------------------------------------

    def _resolve_chain(self, agent_role: str | None) -> list[str]:
        """Return the ordered model chain for *agent_role*."""
        if agent_role and agent_role in self._routes:
            chain = self._routes[agent_role].models
            if chain:
                return chain
        return self._default_chain

    def _get_provider(self, model_id: str) -> BaseModelProvider:
        """Resolve the provider instance for *model_id*."""
        profile = self._profiles.get(model_id)
        provider_name = profile.provider if profile else "easycli"
        provider = self._providers.get(provider_name)
        if provider is None:
            raise ProviderError(
                f"No provider registered under '{provider_name}' (needed by model '{model_id}')",
                retryable=False,
            )
        return provider

    async def route(
        self,
        messages: list[dict[str, str]],
        *,
        agent_role: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        response_format: dict[str, Any] | None = None,
    ) -> ModelResponse:
        """Route a completion request through the fallback chain.

        Tries each model in the chain for *agent_role*. On failure, falls
        through to the next model. Raises the last error if all models fail.

        Args:
            messages: Chat messages.
            agent_role: Logical role of the calling agent (e.g. ``"planner"``).
            temperature: Override (falls back to profile default).
            max_tokens: Override (falls back to profile default).
            response_format: Optional response format spec.

        Returns:
            ``ModelResponse`` from the first successful model.

        Raises:
            ProviderError: If every model in the chain fails.
        """
        chain = self._resolve_chain(agent_role)
        log = logger.bind(role=agent_role, chain=chain)
        log.info("route.start")

        last_error: Exception | None = None

        for model_id in chain:
            profile = self._profiles.get(model_id)
            provider = self._get_provider(model_id)
            stats = self._stats.setdefault(model_id, _ModelStats())

            temp = temperature if temperature is not None else (profile.temperature if profile else 0.7)
            mtok = max_tokens if max_tokens is not None else (profile.max_tokens if profile else 4096)

            try:
                t0 = time.monotonic()
                response = await provider.complete(
                    messages,
                    model=model_id,
                    temperature=temp,
                    max_tokens=mtok,
                    response_format=response_format,
                )
                latency = (time.monotonic() - t0) * 1000
                await stats.record_success(latency, response.usage.total_tokens)
                log.info("route.success", model=model_id, latency_ms=round(latency, 1))
                return response

            except Exception as exc:
                await stats.record_failure()
                last_error = exc
                log.warning("route.model_failed", model=model_id, error=str(exc))
                continue

        raise ProviderError(
            f"All models in chain {chain} failed for role '{agent_role}'. "
            f"Last error: {last_error}",
            retryable=False,
        )

    async def route_structured(
        self,
        messages: list[dict[str, str]],
        *,
        agent_role: str | None = None,
        output_schema: dict[str, Any],
    ) -> dict[str, Any]:
        """Route a structured-output request through the fallback chain.

        Only considers models whose profile has ``supports_structured_output=True``.

        Args:
            messages: Chat messages.
            agent_role: Role of the calling agent.
            output_schema: JSON Schema the response must conform to.

        Returns:
            Parsed JSON dict.
        """
        chain = self._resolve_chain(agent_role)
        # Filter to models supporting structured output
        eligible = [
            mid for mid in chain
            if self._profiles.get(mid, ModelProfile(model_id=mid)).supports_structured_output
        ]
        if not eligible:
            eligible = chain  # fall back to trying all

        last_error: Exception | None = None

        for model_id in eligible:
            provider = self._get_provider(model_id)
            stats = self._stats.setdefault(model_id, _ModelStats())

            try:
                t0 = time.monotonic()
                result = await provider.complete_structured(
                    messages,
                    model=model_id,
                    output_schema=output_schema,
                )
                latency = (time.monotonic() - t0) * 1000
                await stats.record_success(latency, 0)
                return result

            except Exception as exc:
                await stats.record_failure()
                last_error = exc
                logger.warning("route_structured.failed", model=model_id, error=str(exc))
                continue

        raise ProviderError(
            f"Structured routing failed for all models {eligible}. Last: {last_error}",
            retryable=False,
        )

    # ---- Statistics ------------------------------------------------------

    def get_stats(self, model_id: str | None = None) -> dict[str, Any]:
        """Return per-model statistics.

        Args:
            model_id: If given, return stats for that model only. Otherwise return all.
        """
        if model_id:
            stats = self._stats.get(model_id)
            return stats.snapshot() if stats else {}
        return {mid: s.snapshot() for mid, s in self._stats.items()}

    def get_best_model(self, agent_role: str | None = None) -> str | None:
        """Return the model with the best success rate in the role's chain."""
        chain = self._resolve_chain(agent_role)
        best_id: str | None = None
        best_rate = -1.0

        for mid in chain:
            stats = self._stats.get(mid)
            if stats and stats.success_rate > best_rate:
                best_rate = stats.success_rate
                best_id = mid

        return best_id or (chain[0] if chain else None)

    # ---- Introspection ---------------------------------------------------

    @property
    def registered_providers(self) -> list[str]:
        """Names of all registered providers."""
        return list(self._providers.keys())

    @property
    def registered_models(self) -> list[str]:
        """IDs of all registered model profiles."""
        return list(self._profiles.keys())

    @property
    def registered_roles(self) -> list[str]:
        """All role names with explicit routes."""
        return list(self._routes.keys())
