"""
Sustained 10-Minute Deep Reasoning & Autonomous Evolution Session (`run_10min_sustained_session.py`)
=============================================================================================
Runs continuously for 10 full minutes as a background enterprise daemon process.
Performs continuous MCTS iteration, multi-agent debate, refactor evaluation, and self-healing.
"""

import asyncio
import sys
import time
from pathlib import Path

root_dir = Path(__file__).resolve().parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from config.settings import settings
from core.meta_brain import MetaBrain
from core.scheduler import Scheduler
from core.agent_factory import AgentFactory
from core.state_manager import StateManager
from core.orchestrator import Orchestrator
from core.continuous_deep_reasoning import ContinuousDeepReasoningManager

async def main():
    print("🧠 [Sustained 10-Minute Deep Reasoning Daemon] Initializing Enterprise Swarm...")
    brain = MetaBrain(api_base=settings.base_url, api_key=settings.api_key, model=settings.model_id)
    scheduler = Scheduler(max_concurrency=4)
    factory = AgentFactory(api_base=settings.base_url, api_key=settings.api_key, model=settings.model_id)
    
    data_dir = root_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    state_mgr = StateManager(db_path=data_dir / "deep_reasoning_10min.db")
    
    orch = Orchestrator(brain, scheduler, factory, state_mgr)
    await orch.initialize()
    
    manager = ContinuousDeepReasoningManager(orch, max_duration_minutes=10)
    
    goal = "Autonomous Enterprise Software Architecture Evolution: Designing and stress-testing zero-defect distributed components with MCTS optimization, multi-agent consensus, and automated testing."
    
    print(f"\n🚀 [10-Minute Sustained Session Started] Goal: {goal}")
    print("⏳ System will run continuously for 10 full minutes in the background without early stopping...\n")
    
    progress_file = root_dir / "PROGRESS.md"
    
    async def progress_callback(iteration, res):
        log_msg = f"🔄 [Iteration {iteration}] Confidence: {res.confidence:.2f} | Success: {res.success} | Strategy: {res.reasoning_strategy}\n"
        print(log_msg)
        with open(progress_file, "a", encoding="utf-8") as f:
            f.write(f"\n- **Time**: {time.strftime('%H:%M:%S')} | {log_msg}")

    result = await manager.execute_deep_reasoning_session(goal, refinement_callback=progress_callback)
    
    print("\n" + "="*70)
    print("✨ [10-MINUTE SUSTAINED DEEP REASONING SESSION COMPLETED]")
    print("="*70)
    print(f"Total Iterations : {result['total_iterations']}")
    print(f"Final Confidence : {result['confidence']}")
    print(f"Duration         : {result['duration_seconds']}s")
    print("="*70)
    
    await orch.shutdown()

if __name__ == "__main__":
    asyncio.run(main())
