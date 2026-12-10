# coding: utf-8
"""
Meta-Agent / Complexity Router (`meta_brain.py`).
"""

from __future__ import annotations
import json
import re
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

import httpx
import structlog

logger = structlog.get_logger(__name__)


class ComplexityLevel(str, Enum):
    QUICK = "quick"
    NORMAL = "normal"
    DEEP = "deep"
    ULTIMATE = "ultimate"


class ReasoningStrategy(str, Enum):
    DIRECT = "direct"
    CHAIN_OF_THOUGHT = "chain_of_thought"
    TREE_OF_THOUGHT = "tree_of_thought"
    DEBATE = "debate"
    MULTI_PERSPECTIVE = "multi_perspective"


@dataclass
class AgentAssignment:
    agent_id: str
    role: str
    phase: int = 0
    priority: int = 5
    params: Dict[str, Any] = field(default_factory=dict)
    depends_on: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "role": self.role,
            "phase": self.phase,
            "priority": self.priority,
            "params": self.params,
            "depends_on": self.depends_on,
        }


@dataclass
class TaskPlan:
    complexity: ComplexityLevel
    reasoning_strategy: ReasoningStrategy
    agents: List[AgentAssignment]
    phases: int = 1
    enable_debate: bool = False
    enable_verification: bool = False
    max_iterations: int = 1
    estimated_tokens: int = 0
    rationale: str = ""
    prompt_injection: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "complexity": self.complexity.value,
            "reasoning_strategy": self.reasoning_strategy.value,
            "agents": [a.to_dict() for a in self.agents],
            "phases": self.phases,
            "enable_debate": self.enable_debate,
            "enable_verification": self.enable_verification,
            "max_iterations": self.max_iterations,
            "estimated_tokens": self.estimated_tokens,
            "rationale": self.rationale,
            "prompt_injection": self.prompt_injection,
        }


class MetaBrain:
    """Analyzes task complexity and decomposes requests into multi-agent execution plans."""

    def __init__(self, api_base: str = "http://localhost:8317", api_key: str = "123456", model: str = "gemini-3.5-flash-lite") -> None:
        self._api_base = api_base.rstrip("/")
        if self._api_base.endswith("/v1"):
            self._api_base = self._api_base[:-3]
        self._api_key = api_key
        self._model = model
        self._client: Optional[httpx.AsyncClient] = None
        self._log = logger.bind(component="MetaBrain")

    async def initialize(self) -> None:
        self._client = httpx.AsyncClient(
            base_url=self._api_base,
            headers={"Authorization": f"Bearer {self._api_key}", "Content-Type": "application/json"},
            timeout=30.0,
        )
        self._log.info("meta_brain.initialized")

    async def close(self) -> None:
        if self._client:
            await self._client.aclose()
            self._client = None

    async def analyze_task(self, request: str) -> TaskPlan:
        word_count = len(request.split())
        code_block_count = len(re.findall(r"```", request))