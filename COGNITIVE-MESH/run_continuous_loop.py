"""
CLI Launcher for Continuous Time-Bounded Autonomous Loop Engine (`run_continuous_loop.py`).
"""

from __future__ import annotations

import argparse
import asyncio
from core.continuous_loop_engine import ContinuousLoopEngine

def main() -> None:
    parser = argparse.ArgumentParser(description="Continuous Time-Bounded Autonomous Loop Engine")
    parser.add_argument("--minutes", type=int, default=2, help="Duration in minutes for continuous autonomous execution")
    parser.add_argument("--task", type=str, default="Design a zero-latency distributed multi-agent swarm architecture", help="Initial starting task")
    args = parser.parse_args()

    engine = ContinuousLoopEngine(duration_minutes=args.minutes, initial_task=args.task)
    asyncio.run(engine.run())

if __name__ == "__main__":
    main()
