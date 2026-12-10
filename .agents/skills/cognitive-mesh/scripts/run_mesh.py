"""
Antigravity CLI Integration Script for Cognitive Mesh Ultimate.
Allows the Antigravity agent to invoke the full multi-agent orchestrator programmatically.
"""

from __future__ import annotations

import asyncio
import io
import os
import sys
from pathlib import Path

# Ensure UTF-8 output on Windows
if sys.platform == "win32":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8")
            except Exception:
                pass
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")

# Add COGNITIVE-MESH to path (workspace root is parents[4])
root_dir = Path(__file__).resolve().parents[4] / "COGNITIVE-MESH"
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from core.meta_brain import MetaBrain, ComplexityLevel, ReasoningStrategy
from core.orchestrator import Orchestrator
from core.scheduler import Scheduler
from core.agent_factory import AgentFactory
from core.state_manager import StateManager
from config.settings import settings


async def execute_task(prompt: str, complexity_str: str = "ultimate", strategy_str: str = "tree_of_thought") -> None:
    print(f"\n[Cognitive Mesh CLI] Executing task with complexity [{complexity_str}] & strategy [{strategy_str}]...")
    
    brain = MetaBrain(api_base=settings.base_url, api_key=settings.api_key, model=settings.chief_model_id)
    scheduler = Scheduler(max_concurrency=5)
    factory = AgentFactory(api_base=settings.base_url, api_key=settings.api_key, model=settings.chief_model_id, agents_yaml_path=root_dir / "config" / "agents.yaml")
    state_mgr = StateManager(db_path=root_dir / "data" / "cli_state.db")

    orch = Orchestrator(brain, scheduler, factory, state_mgr)
    await orch.initialize()

    try:
        result = await orch.process(prompt)
        print("\n==================================================")
        print("          COGNITIVE MESH EXECUTION RESULT         ")
        print("==================================================")
        print(f"Task ID    : {result.task_id}")
        print(f"Success    : {result.success}")
        print(f"Complexity : {result.complexity}")
        print(f"Strategy   : {result.reasoning_strategy}")
        print(f"Confidence : {result.confidence * 100:.1f}%")
        print(f"Tokens     : {result.total_tokens}")
        print(f"Latency    : {result.total_latency_ms:.1f} ms")
        print("\n[Final Answer]:\n")
        print(result.output)
        print("==================================================")
    finally:
        await orch.shutdown()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        query = " ".join(sys.argv[1:])
    else:
        query = "Analyze the architecture of multi-agent distributed systems and summarize key reliability principles."
    
    asyncio.run(execute_task(query))