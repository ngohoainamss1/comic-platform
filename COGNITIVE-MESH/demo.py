"""
End-to-End Demonstration Script for Cognitive Mesh Ultimate.

Demonstrates multi-agent reasoning, hybrid RAG, memory retention, tracing, and synthesis.
"""

from __future__ import annotations

import asyncio
import structlog
from core.orchestrator import Orchestrator
from core.meta_brain import MetaBrain
from core.scheduler import Scheduler
from core.agent_factory import AgentFactory
from core.state_manager import StateManager
from knowledge.rag import HybridRAG
from knowledge.retrieval import DocumentIngestion
from memory.semantic_memory import SemanticMemory
from memory.skill_memory import SkillMemory
from observability.tracing import trace_block

logger = structlog.get_logger(__name__)


async def main() -> None:
    print("==================================================")
    print("     COGNITIVE MESH ULTIMATE — E2E DEMO           ")
    print("==================================================")

    # 1. Initialize components
    rag = HybridRAG()
    ingestion = DocumentIngestion(rag)
    ingestion.ingest_text(
        "cognitive_mesh_overview",
        "Cognitive Mesh Ultimate is an advanced multi-agent orchestration framework "
        "supporting reasoning engines (ToT, GoT, Debate, Reflection), hybrid RAG, "
        "semantic memory, and secure tool execution."
    )

    semantic_mem = SemanticMemory(db_path="data/demo_semantic.db")
    await semantic_mem.initialize()
    await semantic_mem.store("demo_fact", "Cognitive Mesh achieves high reliability via Chain of Verification.")

    print("\n[1] Knowledge & Memory initialized successfully.")

    # 2. Run sample query using orchestrator or direct inference
    print("\n[2] Running sample orchestration query...")
    with trace_block("e2e_demo_run"):
        brain = MetaBrain()
        scheduler = Scheduler(max_concurrency=3)
        factory = AgentFactory()
        state_mgr = StateManager(db_path="data/demo_state.db")

        orch = Orchestrator(brain, scheduler, factory, state_mgr)
        await orch.initialize()

        try:
            result = await orch.process("Explain how Cognitive Mesh ensures high reliability and multi-agent reasoning.")
            print("\n------------------- ORCHESTRATION RESULT -------------------")
            print(f"Task ID: {result.task_id}")
            print(f"Success: {result.success}")
            print(f"Complexity: {result.complexity} | Strategy: {result.reasoning_strategy}")
            print(f"Confidence: {result.confidence * 100:.1f}%")
            print(f"Tokens Used: {result.total_tokens} | Latency: {result.total_latency_ms} ms")
            print("\nFinal Output:\n", result.output)
            print("-----------------------------------------------------------")
        finally:
            await orch.shutdown()
            await semantic_mem.close()

    print("\n[3] E2E Demo completed successfully!")


if __name__ == "__main__":
    asyncio.run(main())
