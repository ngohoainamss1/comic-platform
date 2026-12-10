"""Contract tests for reasoning primitives as wired into the orchestrator.

All collaborators are in-memory fakes: these tests never create a database,
contact a provider, or run a real specialist agent.
"""
from __future__ import annotations

from typing import Any

import pytest

import core.orchestrator as orchestrator_module
from core.meta_brain import AgentAssignment, ComplexityLevel, ReasoningStrategy, TaskPlan
from core.orchestrator import Orchestrator
from core.scheduler import TaskResult
from core.state_manager import TaskState
from reasoning import ConsistencyResult, DebateResult, ReflectionResult


class _State:
    """StateManager-compatible in-memory store used by the integration contracts."""

    def __init__(self) -> None:
        self.value: TaskState | None = None

    async def save_state(self, state: TaskState) -> None:
        self.value = state

    async def update_state(self, task_id: str, **changes: Any) -> TaskState:
        assert self.value is not None and self.value.task_id == task_id
        state = self.value
        if "status" in changes:
            state.status = changes["status"]
        if "plan" in changes:
            state.plan = changes["plan"]
        if "agent_result" in changes:
            result = changes["agent_result"]
            state.agent_results[result.agent_id] = result
        if "debate" in changes:
            state.debates.append(changes["debate"])
        if "verification" in changes:
            state.verification_results.append(changes["verification"])
        if "final_output" in changes:
            state.final_output = changes["final_output"]
        if "metadata_patch" in changes:
            state.metadata.update(changes["metadata_patch"])
        return state


class _Brain:
    def __init__(self, plan: TaskPlan) -> None:
        self.plan = plan

    async def analyze_task(self, _: str) -> TaskPlan:
        return self.plan

    async def escalate_complexity(self, _: TaskPlan) -> TaskPlan:
        return self.plan


class _Scheduler:
    async def schedule_dag(self, tasks: list[Any]) -> dict[str, TaskResult]:
        return {
            task.task_id: TaskResult(task.task_id, success=True, result={
                "content": "specialist analysis", "tokens_used": 2,
            })
            for task in tasks
        }


class _Factory:
    def __init__(self) -> None:
        self.prompts: list[tuple[str, str]] = []

    def get_config(self, agent_id: str) -> Any:
        return agent_id

    def create_agent(self, agent_id: str, **_: Any) -> str:
        return agent_id

    def retire_agent(self, _: str) -> None:
        pass

    async def run_agent(self, instance: str, prompt: str, **_: Any) -> dict[str, Any]:
        self.prompts.append((instance, prompt))
        if instance == "verifier":
            return {"content": ('{"confidence": 0.95, "corrections": '
                                '["replace the stale claim"]}'), "tokens_used": 3}
        if instance == "synthesizer":
            return {"content": "final answer", "tokens_used": 5}
        return {"content": f"{instance} response", "tokens_used": 1}


def _plan(complexity: ComplexityLevel, *, debate: bool = False, verify: bool = False) -> TaskPlan:
    return TaskPlan(
        complexity=complexity,
        reasoning_strategy=ReasoningStrategy.DEBATE if debate else ReasoningStrategy.DIRECT,
        agents=[AgentAssignment("analyst", "analyst")],
        enable_debate=debate,
        enable_verification=verify,
    )


@pytest.mark.asyncio
async def test_deep_plan_runs_reasoning_debate_with_agent_callbacks(monkeypatch: pytest.MonkeyPatch) -> None:
    """DEEP debate must use primitive callbacks, not bypass its round/judge protocol."""
    captured: dict[str, Any] = {}

    async def fake_debate(question: str, speakers: Any, judge: Any, *, rounds: int) -> DebateResult:
        captured.update(question=question, speaker_count=len(speakers), rounds=rounds)
        first, second = await speakers[0](question, ()) , await speakers[1](question, ())
        verdict = await judge(question, (first, second))
        return DebateResult((first, second), verdict)

    monkeypatch.setattr(orchestrator_module, "debate", fake_debate, raising=False)
    state, factory = _State(), _Factory()
    result = await Orchestrator(_Brain(_plan(ComplexityLevel.DEEP, debate=True)), _Scheduler(), factory, state).process("Assess it")

    assert result.success
    assert captured == {"question": "Assess it", "speaker_count": 2, "rounds": 2}
    assert [entry["role"] for entry in result.debates] == ["advocate", "critic", "synthesizer"]
    assert result.debates[-1]["content"] == "final answer"


@pytest.mark.asyncio
async def test_verifier_corrections_are_reflected_before_synthesis(monkeypatch: pytest.MonkeyPatch) -> None:
    """Structured verifier corrections must drive a refinement and reach synthesis."""
    calls: list[tuple[str, str]] = []

    async def fake_reflect(initial: dict[str, Any], critique: Any, refine: Any, *, iterations: int, accept: Any = None) -> ReflectionResult:
        feedback = await critique(initial)
        calls.append((initial["content"], feedback))
        refined = await refine(initial, feedback)
        return ReflectionResult(refined, ("replace the stale claim",), 1)

    monkeypatch.setattr(orchestrator_module, "reflect_and_refine", fake_reflect, raising=False)
    state, factory = _State(), _Factory()
    result = await Orchestrator(_Brain(_plan(ComplexityLevel.NORMAL, verify=True)), _Scheduler(), factory, state).process("Check facts")

    assert result.success
    assert calls == [("final answer", "- replace the stale claim")]
    synthesis_prompt = next(prompt for agent, prompt in factory.prompts if agent == "synthesizer" and "Verifier corrections" in prompt)
    assert "Verifier corrections" in synthesis_prompt


@pytest.mark.asyncio
async def test_quick_plan_records_self_consistency_vote_metadata(monkeypatch: pytest.MonkeyPatch) -> None:
    """QUICK answers retain the sampling evidence used to select their output."""
    captured: dict[str, Any] = {}

    async def fake_consistency(prompt: str, sample: Any, *, samples: int, key: Any = lambda value: value) -> ConsistencyResult[str]:
        captured.update(prompt=prompt, samples=samples)
        answer = await sample(prompt)
        content = answer.get("content", "") if isinstance(answer, dict) else str(answer)
        return ConsistencyResult(answer, (answer,) * samples, {content: samples})

    monkeypatch.setattr(orchestrator_module, "self_consistency", fake_consistency, raising=False)
    state, factory = _State(), _Factory()
    result = await Orchestrator(_Brain(_plan(ComplexityLevel.QUICK)), _Scheduler(), factory, state).process("Name a color")

    assert result.success
    assert captured == {"prompt": "Name a color", "samples": 3}
    assert result.metadata["self_consistency"] == {
        "agent_id": "analyst",
        "samples": 3,
        "votes": {"analyst response": 3},
        "selected_answer": "analyst response",
    }
