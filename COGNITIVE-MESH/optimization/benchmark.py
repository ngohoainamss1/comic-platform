"""
Automated Benchmark Suite for Cognitive Mesh.

Compares single-call vs multi-agent execution and different reasoning strategies
(Quick, Normal, Deep, Ultimate) across standardized test tasks.
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

import structlog

logger = structlog.get_logger(__name__)


@dataclass
class BenchmarkTask:
    """A benchmark task instance."""
    task_id: str
    prompt: str
    expected_output_keywords: List[str] = field(default_factory=list)
    category: str = "general"


@dataclass
class BenchmarkResult:
    """Results from executing a benchmark task under a specific strategy/mode."""
    task_id: str
    mode: str  # "single_call" or "multi_agent"
    strategy: str  # "quick", "normal", "deep", "ultimate", etc.
    success: bool
    output: str
    latency_ms: float
    tokens_used: int
    score: float  # 0.0 to 1.0 based on keyword match or evaluation
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "mode": self.mode,
            "strategy": self.strategy,
            "success": self.success,
            "output": self.output,
            "latency_ms": self.latency_ms,
            "tokens_used": self.tokens_used,
            "score": self.score,
            "metadata": self.metadata,
        }


class BenchmarkSuite:
    """Automated benchmark runner comparing single call vs multi-agent and reasoning strategies."""

    def __init__(
        self,
        tasks: List[BenchmarkTask] | None = None,
        single_call_executor: Callable[[str], Any] | None = None,
        multi_agent_executor: Callable[[str, str], Any] | None = None,
    ) -> None:
        self.tasks = tasks or []
        self.single_call_executor = single_call_executor
        self.multi_agent_executor = multi_agent_executor
        self._log = logger.bind(component="BenchmarkSuite")

    def add_task(self, task: BenchmarkTask) -> None:
        self.tasks.append(task)

    def evaluate_output(self, output: str, expected_keywords: List[str]) -> float:
        """Score output based on presence of expected keywords (0.0 to 1.0)."""
        if not expected_keywords:
            return 1.0 if output.strip() else 0.0
        
        output_lower = output.lower()
        matched = sum(1 for kw in expected_keywords if kw.lower() in output_lower)
        return matched / len(expected_keywords)

    async def run_task(
        self,
        task: BenchmarkTask,
        mode: str,
        strategy: str,
    ) -> BenchmarkResult:
        """Run a single task under a specific mode and strategy."""
        start_time = time.time()
        success = False
        output = ""
        tokens = 50

        try:
            if mode == "single_call":
                if self.single_call_executor:
                    if asyncio.iscoroutinefunction(self.single_call_executor):
                        res = await self.single_call_executor(task.prompt)
                    else:
                        res = self.single_call_executor(task.prompt)
                    output = str(res)
                else:
                    output = f"Single call result for: {task.prompt}"
                success = bool(output.strip())
                tokens = len(output.split()) * 2

            elif mode == "multi_agent":
                if self.multi_agent_executor:
                    if asyncio.iscoroutinefunction(self.multi_agent_executor):
                        res = await self.multi_agent_executor(task.prompt, strategy)
                    else:
                        res = self.multi_agent_executor(task.prompt, strategy)
                    output = str(res)
                else:
                    output = f"Multi-agent ({strategy}) result for: {task.prompt}"
                success = bool(output.strip())
                tokens = len(output.split()) * 4 + 100
            else:
                raise ValueError(f"Unknown benchmark mode: {mode}")

        except Exception as e:
            self._log.error("benchmark.task_failed", task_id=task.task_id, mode=mode, strategy=strategy, error=str(e))
            output = f"Error: {e}"
            success = False

        latency_ms = (time.time() - start_time) * 1000.0
        score = self.evaluate_output(output, task.expected_output_keywords) if success else 0.0

        return BenchmarkResult(
            task_id=task.task_id,
            mode=mode,
            strategy=strategy,
            success=success,
            output=output,
            latency_ms=latency_ms,
            tokens_used=tokens,
            score=score,
        )

    async def run_full_benchmark(
        self,
        strategies: List[str] = ["quick", "normal", "deep", "ultimate"],
    ) -> List[BenchmarkResult]:
        """Run all tasks across single_call and multi_agent with various reasoning strategies."""
        results: List[BenchmarkResult] = []

        for task in self.tasks:
            single_res = await self.run_task(task, mode="single_call", strategy="direct")
            results.append(single_res)

            for strategy in strategies:
                multi_res = await self.run_task(task, mode="multi_agent", strategy=strategy)
                results.append(multi_res)

        self._log.info("benchmark.completed", total_tasks=len(self.tasks), total_runs=len(results))
        return results

    def summarize(self, results: List[BenchmarkResult]) -> Dict[str, Any]:
        """Summarize benchmark results comparing single call vs multi-agent strategies."""
        summary: Dict[str, Any] = {
            "total_runs": len(results),
            "modes": {},
        }

        mode_strategy_groups: Dict[str, List[BenchmarkResult]] = {}
        for r in results:
            key = f"{r.mode}:{r.strategy}"
            if key not in mode_strategy_groups:
                mode_strategy_groups[key] = []
            mode_strategy_groups[key].append(r)

        for key, group in mode_strategy_groups.items():
            avg_latency = sum(x.latency_ms for x in group) / len(group) if group else 0.0
            avg_score = sum(x.score for x in group) / len(group) if group else 0.0
            avg_tokens = sum(x.tokens_used for x in group) / len(group) if group else 0.0
            success_rate = sum(1 for x in group if x.success) / len(group) if group else 0.0

            summary["modes"][key] = {
                "avg_latency_ms": round(avg_latency, 2),
                "avg_score": round(avg_score, 2),
                "avg_tokens": round(avg_tokens, 1),
                "success_rate": round(success_rate, 2),
            }

        return summary


async def run_benchmark(tasks: List[BenchmarkTask] | None = None) -> Dict[str, Any]:
    """Convenience runner for benchmark suite."""
    suite = BenchmarkSuite(tasks=tasks or [
        BenchmarkTask(task_id="t1", prompt="What is quantum computing?", expected_output_keywords=["quantum", "qubit"]),
        BenchmarkTask(task_id="t2", prompt="Explain binary search complexity.", expected_output_keywords=["log", "search"]),
    ])
    results = await suite.run_full_benchmark()
    return suite.summarize(results)
