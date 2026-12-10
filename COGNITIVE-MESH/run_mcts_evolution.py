"""
Continuous MCTS Evolution Runner (`run_mcts_evolution.py`).
Executes continuous MCTS code variant searches and AST mutations in the background.
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

root_dir = Path(__file__).resolve().parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from core.mcts_evolution_engine import MCTSEvolutionEngine


async def main() -> None:
    print("================================================================")
    print("   COGNITIVE MESH — INFERENCE-TIME MCTS EVOLUTION ENGINE        ")
    print("================================================================")

    engine = MCTSEvolutionEngine(workspace_dir=root_dir.parent)
    targets = [
        root_dir / "core" / "orchestrator.py",
        root_dir / "knowledge" / "rag.py",
    ]

    cycle = 0
    try:
        while True:
            cycle += 1
            print(f"\n[MCTS Cycle #{cycle}] Starting inference-time search across codebase...")
            for target in targets:
                if target.exists():
                    success = await engine.evolve_with_mcts(target, "Optimize search efficiency and concurrency resilience.")
                    if success:
                        print(f"✨ [MCTS] Successfully evolved {target.name} via MCTS variant search!")
                    else:
                        print(f"🛡️ [MCTS] Variant search validation failed for {target.name}, keeping stable version.")
                await asyncio.sleep(10)
            print(f"\n💤 MCTS Cycle #{cycle} completed. Resting 60s...")
            await asyncio.sleep(60)
    except asyncio.CancelledError:
        print("\n🛑 MCTS Evolution stopped.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 Stopped by user.")
