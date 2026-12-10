"""Unit tests for Phase 6 Optimization components (Prompt Optimizer and Benchmark Suite)."""
from __future__ import annotations

import pytest

from optimization import (
    Signature,
    Example,
    Predictor,
    BootstrapFewShot,
    InstructionOptimizer,
    BenchmarkTask,
    BenchmarkSuite,
    run_benchmark,
)


@pytest.mark.asyncio
async def test_signature_and_predictor() -> None:
    sig = Signature(
        instruction="Answer the math question.",
        inputs=["question"],
        outputs=["answer"],
    )
    prompt = sig.format_prompt({"question": "What is 2+2?"})
    assert "Answer the math question." in prompt
    assert "What is 2+2?" in prompt

    async def mock_llm(prompt: str) -> str:
        return "Thinking process...\nanswer: 4"

    predictor = Predictor(signature=sig, llm_client=mock_llm)
    res = await predictor(question="What is 2+2?")
    assert res["answer"] == "4"


@pytest.mark.asyncio
async def test_bootstrap_few_shot() -> None:
    sig = Signature(instruction="Classify sentiment.", inputs=["text"], outputs=["sentiment"])
    predictor = Predictor(signature=sig)

    trainset = [
        Example(inputs={"text": "I love this product!"}, outputs={"sentiment": "positive"}),
        Example(inputs={"text": "Worst service ever."}, outputs={"sentiment": "negative"}),
    ]

    def metric(ex: Example, pred: dict) -> float:
        expected = ex.outputs.get("sentiment", "")
        actual = pred.get("sentiment", "")
        return 1.0 if expected.lower() in str(actual).lower() else 0.0

    optimizer = BootstrapFewShot(metric=metric, max_bootstrapped_demos=2)
    result = await optimizer.compile(predictor, trainset)
    assert result.best_score >= 0.0
    assert len(result.optimized_predictor.demos) <= 2


@pytest.mark.asyncio
async def test_instruction_optimizer() -> None:
    sig = Signature(instruction="Basic instruction.", inputs=["q"], outputs=["a"])
    predictor = Predictor(signature=sig)

    valset = [
        Example(inputs={"q": "hi"}, outputs={"a": "hello"}),
    ]

    def metric(ex: Example, pred: dict) -> float:
        return 1.0

    candidates = ["Be extremely concise.", "Be very detailed."]
    optimizer = InstructionOptimizer(metric=metric, candidate_instructions=candidates)
    result = await optimizer.compile(predictor, valset)
    assert result.best_score == 1.0
    assert result.best_instruction in candidates or result.best_instruction == "Basic instruction."


@pytest.mark.asyncio
async def test_benchmark_suite() -> None:
    tasks = [
        BenchmarkTask(task_id="b1", prompt="Explain photosynthesis.", expected_output_keywords=["plant", "light"]),
    ]

    async def single_exec(prompt: str) -> str:
        return "Plants use light to produce energy through photosynthesis."

    async def multi_exec(prompt: str, strategy: str) -> str:
        return f"Multi-agent strategy {strategy}: plants use light and energy."

    suite = BenchmarkSuite(
        tasks=tasks,
        single_call_executor=single_exec,
        multi_agent_executor=multi_exec,
    )

    results = await suite.run_full_benchmark(strategies=["quick", "deep"])
    assert len(results) > 0

    summary = suite.summarize(results)
    assert "modes" in summary
    assert "single_call:direct" in summary["modes"]
    assert "multi_agent:quick" in summary["modes"]
    assert "multi_agent:deep" in summary["modes"]


@pytest.mark.asyncio
async def test_convenience_run_benchmark() -> None:
    summary = await run_benchmark()
    assert isinstance(summary, dict)
    assert "total_runs" in summary
