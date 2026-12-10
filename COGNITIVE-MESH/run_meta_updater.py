"""
Real-Time Continuous Self-Modification Runner (`run_meta_updater.py`).
Commands MetaUpdaterEngine to continuously self-modify, patch, and evolve the system.
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

root_dir = Path(__file__).resolve().parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from core.meta_updater_engine import MetaUpdaterEngine


async def main() -> None:
    print("================================================================")
    print("   COGNITIVE MESH — REAL-TIME SELF-MODIFYING MASTER ENGINE      ")
    print("================================================================")

    engine = MetaUpdaterEngine(workspace_dir=root_dir.parent)
    cycle = 0

    try:
        while True:
            cycle += 1
            print(f"\n================================================================")
            print(f"  [Meta-Updater] Continuous Self-Modification Cycle #{cycle}")
            print(f"================================================================")

            await engine.self_modify_cycle(cycle)

            print(f"\n💤 Cycle #{cycle} completed. Resting 60s before next self-modification wave...")
            await asyncio.sleep(60)

    except asyncio.CancelledError:
        print("\n🛑 Meta-Updater engine stopped.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 Stopped by user.")
