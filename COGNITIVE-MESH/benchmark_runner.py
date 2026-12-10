"""
Advanced Benchmark & Evaluation Runner for Cognitive Mesh Ultimate.

Executes benchmark suites across different reasoning strategies and complexities,
collecting performance metrics (latency, token usage, confidence, success rate).
"""

from __future__ import annotations

import asyncio
import time
import structlog
from typing import Any, Dict, List
from core.orchestrator import Orchestrator
from core.meta_brain import MetaBrain, ComplexityLevel, ReasoningStrategy, TaskPlan, AgentAssignment
from core.scheduler import Scheduler
from core.agent_factory import AgentFactory
from core.state_manager import StateManager

logger = structlog.get_logger(__name__)


async def run_benchmarks() -> None:
    print("==================================================")
    print("   COGNITIVE MESH — ADVANCED BENCHMARK RUNNER     ")
    print("==================================================")

    test_queries = [
        "What is 2 + 2?",
        "Explain the principles of quantum entanglement in simple terms.",
        "Compare synchronous vs asynchronous execution in Python asyncio.",
    ]

    brain = MetaBrain()
    scheduler = Scheduler(max_concurrency=5)
    factory = AgentFactory()
    state_mgr = StateManager(db_path="data/benchmark_state.db")

    orch = Orchestrator(brain, scheduler, factory, state_mgr)
    await orch.initialize()

    results: List[Dict[str, Any]] = []

    try:
        for idx, query in enumerate(test_queries, 1):
            print(f"\n[Benchmark {idx}/{len(test_queries)}] Query: '{query}'")
            t0 = time.perf_counter()
            res = await orch.process(query)
            elapsed = (time.perf_counter() - t0) * 1000

            metrics = {
                "query": query,
                "success": res.status == "success",
                "complexity": res.complexity,
                "strategy": res.reasoning_strategy,
                "confidence": res.confidence_level,
                "tokens": res.total_tokens,
                "latency_ms": res.total_latency_ms,
                "wall_time_ms": round(elapsed, 2),
            }
            results.append(metrics)
            print(f" -> Success: {res.status == 'success'} | Complexity: {res.complexity} | Tokens: {res.total_tokens} | Latency: {res.total_latency_ms}ms")

        print("\n==================================================")
        print("                BENCHMARK SUMMARY                 ")
        print("==================================================")
        for r in results:
            print(f"• Query: {r['query'][:40]}...")
            print(f"  Status: {'✅ PASS' if r['success'] else '❌ FAIL'} | Complexity: {r['complexity']} | Strategy: {r['strategy']}")
            print(f"  Confidence: {r['confidence']*100:.0f}% | Tokens: {r['tokens']} | Latency: {r['latency_ms']}ms")
            print("-" * 50)

    finally:
        await orch.shutdown()


if __name__ == "__main__":
    asyncio.run(run_benchmarks())
