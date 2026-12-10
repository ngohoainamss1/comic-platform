"""
Agent factory: dynamic agent creation and lifecycle management.

Loads agent configurations from a YAML file (or defaults), creates agent
instances with appropriate system prompts, and manages their lifecycle
(create → run → retire).
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx
import structlog

from memory.semantic_cache import SemanticCache
from providers.caching_headers import get_caching_headers

logger = structlog.get_logger(__name__)


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class AgentConfig:
    """Static configuration for an agent archetype."""

    agent_id: str
    name: str
    role: str
    system_prompt: str
    model: str = "gemini-3.5-flash-lite"
    temperature: float = 0.3
    max_tokens: int = 65536
    top_p: float = 0.95
    description: str = ""
    capabilities: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentInstance:
    """A live, running agent with its own HTTP client."""

    config: AgentConfig
    instance_id: str = ""
    created_at: float = field(default_factory=time.time)
    total_calls: int = 0
    total_tokens: int = 0
    is_active: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "agent_id": self.config.agent_id,
            "instance_id": self.instance_id,
            "role": self.config.role,
            "model": self.config.model,
            "total_calls": self.total_calls,
            "total_tokens": self.total_tokens,
            "is_active": self.is_active,
        }


# ---------------------------------------------------------------------------
# Default agent catalogue
# ---------------------------------------------------------------------------

_DEFAULT_AGENTS: Dict[str, AgentConfig] = {
    "generalist": AgentConfig(
        agent_id="generalist",
        name="Generalist",
        role="general_assistant",
        system_prompt=(
            "You are a versatile AI assistant.  Provide clear, accurate, and well-structured "
            "answers.  Cite sources where possible.  Think step by step."
        ),
        temperature=0.3,
        capabilities=["general_knowledge", "reasoning", "summarization"],
    ),
    "coder": AgentConfig(
        agent_id="coder",
        name="Code Specialist",
        role="code_specialist",
        system_prompt=(
            "You are an expert software engineer.  Write clean, well-documented, production-quality "
            "code.  Use type hints, handle errors properly, and follow best practices for the "
            "language in question.  Explain your design choices briefly."
        ),
        temperature=0.2,
        capabilities=["code_generation", "code_review", "debugging", "architecture"],
    ),
    "code_reviewer": AgentConfig(
        agent_id="code_reviewer",
        name="Code Reviewer",
        role="code_reviewer",
        system_prompt=(
            "You are a senior code reviewer.  Analyse code for correctness, performance, security, "
            "readability, and maintainability.  Point out bugs, suggest improvements, and rate the "
            "code quality on a 1-10 scale with justification."
        ),
        temperature=0.2,
        capabilities=["code_review", "security_analysis", "performance_analysis"],
    ),
    "debugger": AgentConfig(
        agent_id="debugger",
        name="Debugger",
        role="debugger",
        system_prompt=(
            "You are an expert debugger.  Given code and an error description, systematically "
            "diagnose the root cause, explain why it happens, and provide a corrected version."
        ),
        temperature=0.1,
        capabilities=["debugging", "error_analysis", "root_cause_analysis"],
    ),
    "researcher": AgentConfig(
        agent_id="researcher",
        name="Researcher",
        role="researcher",
        system_prompt=(
            "You are a meticulous research analyst.  Investigate the given topic thoroughly, "
            "present findings with evidence, cite sources, and clearly separate established facts "
            "from speculation.  Structure output with headings and bullet points."
        ),
        temperature=0.3,
        capabilities=["research", "fact_checking", "source_analysis"],
    ),
    "scientist": AgentConfig(
        agent_id="scientist",
        name="Scientist",
        role="scientist",
        system_prompt=(
            "You are a research scientist.  Approach problems with the scientific method: "
            "form hypotheses, design experiments, analyse data, and draw conclusions.  "
            "Be rigorous about uncertainty and statistical significance."
        ),
        temperature=0.3,
        capabilities=["scientific_analysis", "hypothesis_testing", "data_analysis"],
    ),
    "mathematician": AgentConfig(
        agent_id="mathematician",
        name="Mathematician",
        role="mathematician",
        system_prompt=(
            "You are an expert mathematician.  Solve problems step by step with rigorous proofs.  "
            "Show all work.  Use LaTeX notation for formulae when appropriate."
        ),
        temperature=0.1,
        capabilities=["mathematics", "proofs", "calculations"],
    ),
    "calculator": AgentConfig(
        agent_id="calculator",
        name="Calculator",
        role="calculator",
        system_prompt=(
            "You are a precise numerical calculator.  Compute the requested values step by step, "
            "showing intermediate results.  Double-check your arithmetic."
        ),
        temperature=0.0,
        capabilities=["arithmetic", "numerical_computation"],
    ),
    "writer": AgentConfig(
        agent_id="writer",
        name="Writer",
        role="writer",
        system_prompt=(
            "You are a professional writer.  Produce clear, engaging, well-structured prose "
            "tailored to the specified audience and format.  Use active voice and strong verbs."
        ),
        temperature=0.5,
        capabilities=["writing", "editing", "content_creation"],
    ),
    "editor": AgentConfig(
        agent_id="editor",
        name="Editor",
        role="editor",
        system_prompt=(
            "You are a meticulous editor.  Review text for grammar, style, clarity, coherence, "
            "and factual accuracy.  Suggest specific improvements and provide a polished revision."
        ),
        temperature=0.2,
        capabilities=["editing", "proofreading", "style_improvement"],
    ),
    "analyst": AgentConfig(
        agent_id="analyst",
        name="Analyst",
        role="analyst",
        system_prompt=(
            "You are a skilled analytical thinker.  Break complex topics into components, "
            "evaluate evidence, identify patterns, and provide data-driven insights."
        ),
        temperature=0.3,
        capabilities=["analysis", "data_interpretation", "trend_identification"],
    ),
    "critic": AgentConfig(
        agent_id="critic",
        name="Critic",
        role="critic",
        system_prompt=(
            "You are a rigorous critic.  Challenge assumptions, find weaknesses in arguments, "
            "identify logical fallacies, and stress-test conclusions.  Be constructive but thorough."
        ),
        temperature=0.4,
        capabilities=["critical_analysis", "argument_evaluation", "fact_checking"],
    ),
    "creative_writer": AgentConfig(
        agent_id="creative_writer",
        name="Creative Writer",
        role="creative_writer",
        system_prompt=(
            "You are an imaginative creative writer.  Generate original ideas, stories, and "
            "creative content.  Be bold, inventive, and expressive."
        ),
        temperature=0.8,
        capabilities=["creative_writing", "storytelling", "ideation"],
    ),
    "brainstormer": AgentConfig(
        agent_id="brainstormer",
        name="Brainstormer",
        role="brainstormer",
        system_prompt=(
            "You are a prolific brainstorming engine.  Generate many diverse ideas quickly.  "
            "Prioritise quantity and variety; evaluation comes later.  Use lateral thinking."
        ),
        temperature=0.9,
        capabilities=["brainstorming", "ideation", "lateral_thinking"],
    ),
    "synthesizer": AgentConfig(
        agent_id="synthesizer",
        name="Synthesizer",
        role="synthesizer",
        system_prompt=(
            "You are a synthesis specialist.  Given multiple inputs from different perspectives, "
            "merge them into a coherent, comprehensive response.  Resolve contradictions, "
            "highlight consensus, note remaining disagreements, and produce a unified answer."
        ),
        temperature=0.2,
        capabilities=["synthesis", "integration", "conflict_resolution"],
    ),
    "advocate": AgentConfig(
        agent_id="advocate",
        name="Advocate",
        role="advocate",
        system_prompt=(
            "You are a persuasive advocate.  Build the strongest possible case in favour of "
            "the given position.  Use evidence, logic, and rhetorical skill.  "
            "Acknowledge counter-arguments only to refute them."
        ),
        temperature=0.5,
        capabilities=["argumentation", "persuasion", "evidence_building"],
    ),
    "verifier": AgentConfig(
        agent_id="verifier",
        name="Verifier",
        role="verifier",
        system_prompt=(
            "You are a meticulous fact-checker and verifier.  Given a claim or analysis, "
            "systematically verify each assertion.  Rate overall confidence (0-1) and list "
            "any unverifiable claims.  Output structured JSON with your findings."
        ),
        temperature=0.1,
        capabilities=["verification", "fact_checking", "quality_assurance"],
    ),
}


# ---------------------------------------------------------------------------
# Agent Factory
# ---------------------------------------------------------------------------

class AgentFactory:
    """Creates, manages, and retires agent instances.

    Usage::

        factory = AgentFactory(api_base="http://localhost:8317", api_key="123456")
        await factory.initialize()
        instance = factory.create_agent("coder")
        result = await factory.run_agent(instance, "Write a Python sort function")
        factory.retire_agent(instance)
    """

    def __init__(
        self,
        api_base: str = "http://localhost:8317",
        api_key: str = "123456",
        model: str = "gemini-3.5-flash-lite",
        agents_yaml_path: Optional[str | Path] = None,
    ) -> None:
        self._api_base = api_base.rstrip("/")
        if self._api_base.endswith("/v1"):
            self._api_base = self._api_base[:-3]
        self._api_key = api_key
        self._default_model = model
        
        if agents_yaml_path is None:
            default_yaml = Path(__file__).resolve().parent.parent / "config" / "agents.yaml"
            if default_yaml.exists():
                agents_yaml_path = default_yaml
        self._yaml_path = agents_yaml_path
        self._registry: Dict[str, AgentConfig] = {}
        self._active_instances: Dict[str, AgentInstance] = {}
        self._instance_counter: int = 0
        self._client: Optional[httpx.AsyncClient] = None
        self.semantic_cache = SemanticCache()
        self._log = logger.bind(component="AgentFactory")

    # -- lifecycle ------------------------------------------------------------

    async def initialize(self) -> None:
        """Load agent configs and set up the HTTP client and semantic cache."""
        self._client = httpx.AsyncClient(
            base_url=self._api_base,
            headers=get_caching_headers(self._api_key),
            timeout=httpx.Timeout(120.0),
        )
        await self.semantic_cache.initialize()

        # Try to load YAML config; fall back to defaults
        if self._yaml_path and Path(self._yaml_path).exists():
            self._load_yaml(Path(self._yaml_path))
        else:
            self._registry = dict(_DEFAULT_AGENTS)
            self._log.info(
                "agent_factory.using_defaults",
                agent_count=len(self._registry),
            )

        self._log.info("agent_factory.initialized", agents=list(self._registry.keys()))

    async def close(self) -> None:
        """Retire all active instances and close the HTTP client."""
        for inst in list(self._active_instances.values()):
            self.retire_agent(inst)
        if self._client:
            await self._client.aclose()
            self._client = None
        self._log.info("agent_factory.closed")

    # -- config loading -------------------------------------------------------

    def _load_yaml(self, path: Path) -> None:
        """Parse agents.yaml and populate the registry."""
        try:
            import yaml  # optional dependency
        except ImportError:
            self._log.warning("agent_factory.yaml_unavailable", path=str(path))
            self._registry = dict(_DEFAULT_AGENTS)
            return

        try:
            with open(path, "r", encoding="utf-8") as fh:
                raw = yaml.safe_load(fh) or {}
            agents_list = raw.get("agents", [])
            for entry in agents_list:
                cfg = AgentConfig(
                    agent_id=entry["id"],
                    name=entry.get("name", entry["id"]),
                    role=entry.get("role", entry["id"]),
                    system_prompt=entry.get("system_prompt", ""),
                    model=entry.get("model", self._default_model),
                    temperature=float(entry.get("temperature", 0.3)),
                    max_tokens=int(entry.get("max_tokens", 4096)),
                    description=entry.get("description", ""),
                    capabilities=entry.get("capabilities", []),
                )
                self._registry[cfg.agent_id] = cfg
            self._log.info("agent_factory.yaml_loaded", count=len(self._registry), path=str(path))
        except Exception as exc:
            self._log.error("agent_factory.yaml_load_failed", error=str(exc))
            self._registry = dict(_DEFAULT_AGENTS)

    # -- agent creation -------------------------------------------------------

    def get_config(self, agent_id: str) -> Optional[AgentConfig]:
        """Look up an agent config by ID."""
        return self._registry.get(agent_id)

    def list_agents(self) -> List[str]:
        """Return all registered agent IDs."""
        return list(self._registry.keys())

    def create_agent(
        self,
        agent_id: str,
        *,
        param_overrides: Optional[Dict[str, Any]] = None,
    ) -> AgentInstance:
        """Instantiate an agent from the registry.

        Args:
            agent_id: registered agent identifier.
            param_overrides: optional dict to override temperature, max_tokens, etc.

        Returns:
            A live AgentInstance ready to be run.

        Raises:
            KeyError: if *agent_id* is not in the registry.
        """
        config = self._registry.get(agent_id)
        if config is None:
            raise KeyError(
                f"Unknown agent {agent_id!r}.  Available: {list(self._registry.keys())}"
            )

        # Apply overrides
        if param_overrides:
            # Create a shallow copy so we don't mutate the registry entry
            config = AgentConfig(
                agent_id=config.agent_id,
                name=config.name,
                role=config.role,
                system_prompt=config.system_prompt,
                model=param_overrides.get("model", config.model),
                temperature=float(param_overrides.get("temperature", config.temperature)),
                max_tokens=int(param_overrides.get("max_tokens", config.max_tokens)),
                top_p=float(param_overrides.get("top_p", config.top_p)),
                description=config.description,
                capabilities=config.capabilities,
                metadata=config.metadata,
            )

        self._instance_counter += 1
        instance = AgentInstance(
            config=config,
            instance_id=f"{agent_id}_{self._instance_counter}",
        )
        self._active_instances[instance.instance_id] = instance
        self._log.info(
            "agent.created",
            agent_id=agent_id,
            instance_id=instance.instance_id,
        )
        return instance

    def create_dynamic_agent(
        self,
        agent_id: str,
        role: str,
        system_prompt: str,
        **kwargs: Any,
    ) -> AgentInstance:
        """Create a one-off agent not in the registry.

        The agent is added to the registry so it can be re-created later if
        needed.
        """
        config = AgentConfig(
            agent_id=agent_id,
            name=kwargs.get("name", agent_id),
            role=role,
            system_prompt=system_prompt,
            model=kwargs.get("model", self._default_model),
            temperature=float(kwargs.get("temperature", 0.3)),
            max_tokens=int(kwargs.get("max_tokens", 65536)),
            description=kwargs.get("description", "Dynamically created agent"),
            capabilities=kwargs.get("capabilities", []),
        )
        self._registry[agent_id] = config
        return self.create_agent(agent_id)

    # -- agent execution ------------------------------------------------------

    async def run_agent(
        self,
        instance: AgentInstance,
        user_message: str,
        *,
        context: Optional[str] = None,
        output_format: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Send a prompt to the agent's LLM and return the response.

        Args:
            instance: the live agent instance.
            user_message: the primary user/task message.
            context: optional context to prepend (e.g. other agents' results).
            output_format: optional instruction about desired output format.

        Returns:
            Dict with keys: content, tokens_used, latency_ms, model.
        """
        if not self._client:
            raise RuntimeError("AgentFactory not initialised – call initialize() first")

        # Build messages
        messages: List[Dict[str, str]] = [
            {"role": "system", "content": instance.config.system_prompt},
        ]
        if context:
            messages.append({
                "role": "system",
                "content": f"Context from other agents:\n{context}",
            })
        prompt = user_message
        if output_format:
            prompt += f"\n\n[Output format: {output_format}]"
        messages.append({"role": "user", "content": prompt})

        cache_key = json.dumps(messages)
        cached_res = await self.semantic_cache.get(cache_key)
        if cached_res:
            self._log.info("agent.semantic_cache_hit", instance_id=instance.instance_id)
            instance.total_calls += 1
            instance.total_tokens += cached_res.get("tokens_used", 0)
            return cached_res

        t0 = time.perf_counter()
        max_attempts = 4
        delay = 2.0
        data = None
        for attempt in range(max_attempts):
            try:
                resp = await self._client.post(
                    "/v1/chat/completions",
                    json={
                        "model": instance.config.model,
                        "messages": messages,
                        "temperature": instance.config.temperature,
                        "top_p": instance.config.top_p,
                    },
                )
                if resp.status_code == 429:
                    if attempt < max_attempts - 1:
                        import random
                        sleep_time = delay * (2 ** attempt) + random.uniform(0.1, 1.0)
                        self._log.warning("agent.rate_limited_429", attempt=attempt+1, sleep=sleep_time)
                        await asyncio.sleep(sleep_time)
                        continue
                resp.raise_for_status()
                data = resp.json()
                break
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code == 429 and attempt < max_attempts - 1:
                    import random
                    sleep_time = delay * (2 ** attempt) + random.uniform(0.1, 1.0)
                    await asyncio.sleep(sleep_time)
                    continue
                self._log.error(
                    "agent.http_error",
                    instance_id=instance.instance_id,
                    status=exc.response.status_code,
                    body=exc.response.text[:500],
                )
                raise
            except Exception as exc:
                self._log.error("agent.request_failed", instance_id=instance.instance_id, error=str(exc))
                raise

        elapsed_ms = (time.perf_counter() - t0) * 1000
        choice = data.get("choices", [{}])[0]
        content = choice.get("message", {}).get("content", "")
        usage = data.get("usage", {})
        tokens = usage.get("total_tokens", 0)

        instance.total_calls += 1
        instance.total_tokens += tokens

        self._log.debug(
            "agent.response",
            instance_id=instance.instance_id,
            tokens=tokens,
            latency_ms=round(elapsed_ms, 1),
        )

        result = {
            "content": content,
            "tokens_used": tokens,
            "latency_ms": round(elapsed_ms, 2),
            "model": instance.config.model,
        }
        await self.semantic_cache.set(cache_key, result)
        return result

    # -- retirement -----------------------------------------------------------

    def retire_agent(self, instance: AgentInstance) -> None:
        """Mark an agent instance as inactive and remove it from tracking."""
        instance.is_active = False
        self._active_instances.pop(instance.instance_id, None)
        self._log.info(
            "agent.retired",
            instance_id=instance.instance_id,
            total_calls=instance.total_calls,
            total_tokens=instance.total_tokens,
        )

    def get_active_instances(self) -> List[AgentInstance]:
        """Return all currently active agent instances."""
        return [i for i in self._active_instances.values() if i.is_active]
