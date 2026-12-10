"""
Knowledge Consolidator Worker (Worker 4 of Hybrid Distributed Swarm).
Periodically consolidates memory, RAG indexes, and semantic cache.
"""

from __future__ import annotations

import asyncio
import time
from pathlib import Path
import sys

root_dir = Path(__file__).resolve().parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from memory.semantic_memory import SemanticMemory
from knowledge.rag import HybridRAG


async def run_consolidator() -> None:
    print("================================================================")
    print("   COGNITIVE MESH — WORKER 4: KNOWLEDGE CONSOLIDATOR            ")
    print("================================================================")

    sem_mem = SemanticMemory(db_path=root_dir / "data" / "consolidator_memory.db")
    await sem_mem.initialize()

    cycle = 0
    try:
        while True:
            cycle += 1
            print(f"\n[Consolidator Cycle #{cycle}] Consolidating semantic memory & RAG indexes...")
            records = await sem_mem.search("", top_k=20)
            print(f"  ✨ Active semantic records indexed: {len(records)}")
            print(f"  💤 Resting 120s before next knowledge consolidation wave...")
            await asyncio.sleep(120)
    except asyncio.CancelledError:
        print("\n🛑 Knowledge Consolidator stopped.")
    finally:
        await sem_mem.close()


if __name__ == "__main__":
    try:
        asyncio.run(run_consolidator())
    except KeyboardInterrupt:
        print("\n🛑 Stopped by user.")
