"""
Base agent module for the Cognitive Mesh multi-agent system.

Provides the abstract base class that all specialized agents inherit from,
along with core data structures (AgentTask, AgentResult) used for inter-agent
communication and task orchestration.
"""

from __future__ import annotations

import abc
import json
import time
import uuid
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

import httpx

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Core data structures
# ---------------------------------------------------------------------------

class AgentRole(str, Enum):
    """Enumeration of all agent roles in the Cognitive Mesh."""

    PLANNER = "planner"
    ANALYST = "analyst"
    EXPLORER = "explorer"
    RESEARCHER = "researcher"
    CREATOR = "creator"
    DEVELOPER = "developer"
    EXECUTOR = "executor"
    CRITIC = "critic"
    VERIFIER = "verifier"
    SYNTHESIZER = "synthesizer"


@dataclass(frozen=True, slots=True)
class AgentTask:
    """Immutable description of work to be performed by an agent.

    Attributes:
        task_id: Unique identifier for the task.
        instruction: The primary natural-language instruction.
        context: Additional context from prior agent outputs or user data.
        constraints: Guardrails or limits the agent must respect.
        expected_output_format: A short schema hint so the agent knows
            what JSON structure the caller expects.
        metadata: Arbitrary key-value pairs for tracing / extensions.
    """

    task_id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    instruction: str = ""
    context: dict[str, Any] = field(default_factory=dict)
    constraints: list[str] = field(default_factory=list)
    expected_output_format: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class AgentResult:
    """Structured output returned by every agent after execution.

    Attributes:
        agent_id: ID of the agent that produced this result.
        role: The role enum of the producing agent.
        output: The parsed JSON payload (agent-specific schema).
        confidence: Self-assessed confidence score in [0.0, 1.0].
        evidence: Supporting evidence strings.
        sources: Provenance / source references.
        reasoning_summary: Brief chain-of-thought summary.
        tokens_used: Total token consumption (prompt + completion).
        latency_ms: Wall-clock latency of the run in milliseconds.
        error: Non-empty string if the run failed.
    """

    agent_id: str
    role: AgentRole
    output: dict[str, Any] = field(default_factory=dict)
    confidence: float = 0.0
    evidence: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)
    reasoning_summary: str = ""
    tokens_used: int = 0
    latency_ms: float = 0.0
    error: str = ""

    # -- helpers ----------------------------------------------------------

    @property
    def success(self) -> bool:
        """Return True when the result carries no error."""
        return not self.error

    def to_context_dict(self) -> dict[str, Any]:
        """Serialize this result into a dict suitable for passing as context
        to downstream agents."""
        return {
            "agent_id": self.agent_id,
            "role": self.role.value,
            "output": self.output,
            "confidence": self.confidence,
            "evidence": self.evidence,
            "sources": self.sources,
            "reasoning_summary": self.reasoning_summary,
        }


# ---------------------------------------------------------------------------
# Model-provider configuration
# ---------------------------------------------------------------------------

@dataclass(slots=True)
class ModelProviderConfig:
    """Connection details for the LLM backend (OpenAI-compatible API).

    Attributes:
        base_url: API endpoint root (no trailing slash).
        api_key: Bearer token / API key.
        model_id: Model identifier string.
        temperature: Sampling temperature.
        max_tokens: Maximum tokens in the completion.
        timeout_seconds: HTTP request timeout.
    """

    base_url: str = "http://localhost:8317"
    api_key: str = "123456"
    model_id: str = "gemini-3.5-flash-lite"
    temperature: float = 0.3
    max_tokens: int = 4096
    timeout_seconds: float = 120.0


# ---------------------------------------------------------------------------
# Abstract base agent
# ---------------------------------------------------------------------------

class BaseAgent(abc.ABC):
    """Abstract base class for every Cognitive Mesh agent.

    Sub-classes **must** override:
        * ``system_prompt``  (property)
        * ``role``           (property)

    Sub-classes **may** override:
        * ``_parse_response``   – to customise JSON extraction
        * ``_validate_output``  – to add domain-specific checks
    """

    def __init__(
        self,
        *,
        name: str | None = None,
        agent_id: str | None = None,
        model_provider: ModelProviderConfig | None = None,
        config: dict[str, Any] | None = None,
    ) -> None:
        self._agent_id: str = agent_id or uuid.uuid4().hex[:10]
        self._name: str = name or self.__class__.__name__
        self._model_provider: ModelProviderConfig = model_provider or ModelProviderConfig()
        self._config: dict[str, Any] = config or {}

    # -- read-only properties ---------------------------------------------

    @property
    def agent_id(self) -> str:
        """Unique identifier of this agent instance."""
        return self._agent_id

    @property
    def name(self) -> str:
        """Human-readable name of this agent."""
        return self._name

    @property
    def model_provider(self) -> ModelProviderConfig:
        """LLM backend configuration."""
        return self._model_provider

    @property
    def config(self) -> dict[str, Any]:
        """Arbitrary agent-specific configuration."""
        return self._config

    @property
    @abc.abstractmethod
    def role(self) -> AgentRole:
        """The canonical role this agent fulfils."""
        ...

    @property
    @abc.abstractmethod
    def system_prompt(self) -> str:
        """System prompt injected as the first message to the LLM."""
        ...

    # -- public API -------------------------------------------------------

    async def run(self, task: AgentTask) -> AgentResult:
        """Execute the agent on *task* and return a structured result.

        This is the primary entry point.  It:
        1. Builds the message list via ``_build_messages``.
        2. Calls the LLM backend.
        3. Parses and validates the response.
        4. Wraps everything in an ``AgentResult``.
        """
        t0 = time.perf_counter()
        result = AgentResult(agent_id=self.agent_id, role=self.role)

        try:
            messages = await self._build_messages(task)
            raw_text, tokens = await self._call_llm(messages)
            result.tokens_used = tokens

            parsed = await self._parse_response(raw_text)
            valid = await self._validate_output(parsed)

            if not valid:
                logger.warning(
                    "[%s] Output validation failed – returning raw parse.",
                    self.name,
                )

            result.output = parsed
            result.confidence = float(parsed.get("confidence", 0.5))
            result.evidence = parsed.get("evidence", [])
            result.sources = parsed.get("sources", [])
            result.reasoning_summary = parsed.get("reasoning_summary", "")

        except Exception as exc:  # noqa: BLE001
            logger.exception("[%s] Agent run failed: %s", self.name, exc)
            result.error = str(exc)

        result.latency_ms = (time.perf_counter() - t0) * 1000.0
        return result

    # -- internal helpers (overridable) -----------------------------------

    async def _build_messages(self, task: AgentTask) -> list[dict[str, str]]:
        """Construct the chat-completion message list.

        Default implementation: system prompt → user instruction (with
        serialised context, constraints, and expected format).
        """
        user_parts: list[str] = [task.instruction]

        if task.context:
            user_parts.append(
                f"\n\n## Context\n```json\n{json.dumps(task.context, indent=2, default=str)}\n```"
            )
        if task.constraints:
            bullets = "\n".join(f"- {c}" for c in task.constraints)
            user_parts.append(f"\n\n## Constraints\n{bullets}")
        if task.expected_output_format:
            user_parts.append(
                f"\n\n## Expected Output Format\n{task.expected_output_format}"
            )

        return [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": "\n".join(user_parts)},
        ]

    async def _parse_response(self, raw: str) -> dict[str, Any]:
        """Extract a JSON dict from the raw LLM text.

        Handles both bare JSON and ```json ... ``` fenced blocks.
        Falls back to wrapping the text in ``{"raw_text": ...}``.
        """
        text = raw.strip()

        # Try to extract fenced JSON block first
        if "```json" in text:
            start = text.index("```json") + 7
            end = text.index("```", start)
            text = text[start:end].strip()
        elif "```" in text:
            start = text.index("```") + 3
            end = text.index("```", start)
            text = text[start:end].strip()

        # Try direct JSON parse
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                return parsed
            return {"data": parsed}
        except json.JSONDecodeError:
            pass

        # Fallback: find the first { ... } block
        brace_start = text.find("{")
        brace_end = text.rfind("}")
        if brace_start != -1 and brace_end > brace_start:
            try:
                return json.loads(text[brace_start : brace_end + 1])
            except json.JSONDecodeError:
                pass

        return {"raw_text": raw}

    async def _validate_output(self, output: dict[str, Any]) -> bool:
        """Return True if *output* passes basic quality checks.

        Override in sub-classes to add domain-specific validation.
        """
        if "raw_text" in output and len(output) == 1:
            return False
        return True

    # -- LLM call ---------------------------------------------------------

    async def _call_llm(
        self, messages: list[dict[str, str]]
    ) -> tuple[str, int]:
        """Send *messages* to the configured LLM and return (text, token_count).

        Uses an OpenAI-compatible ``/v1/chat/completions`` endpoint.
        """
        url = f"{self._model_provider.base_url}/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self._model_provider.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self._model_provider.model_id,
            "messages": messages,
            "temperature": self._model_provider.temperature,
            "max_tokens": self._model_provider.max_tokens,
        }

        async with httpx.AsyncClient(
            timeout=self._model_provider.timeout_seconds
        ) as client:
            resp = await client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()

        choice = data["choices"][0]
        text: str = choice["message"]["content"]
        usage = data.get("usage", {})
        tokens = usage.get("total_tokens", 0)
        return text, tokens

    # -- dunder -----------------------------------------------------------

    def __repr__(self) -> str:
        return (
            f"<{self.__class__.__name__} name={self.name!r} "
            f"role={self.role.value!r} id={self.agent_id!r}>"
        )
