"""
Sustained 5-Minute Deep Reasoning & Self-Healing Session for Facebook Enterprise Architecture
Runs continuously for 5 full minutes, iterating, auditing, and self-healing.
"""

import asyncio
import sys
from pathlib import Path

root_dir = Path(__file__).resolve().parent.parent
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
    print("🧠 [Sustained 5-Min Deep Reasoning] Initializing Swarm Multi-Agent Core...")
    brain = MetaBrain(api_base=settings.base_url, api_key=settings.api_key, model=settings.model_id)
    scheduler = Scheduler(max_concurrency=4)
    factory = AgentFactory(api_base=settings.base_url, api_key=settings.api_key, model=settings.model_id)
    
    data_dir = root_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    state_mgr = StateManager(db_path=data_dir / "deep_reasoning_5min.db")
    
    orch = Orchestrator(brain, scheduler, factory, state_mgr)
    await orch.initialize()
    
    # Run sustained 5-minute deep reasoning session
    manager = ContinuousDeepReasoningManager(orch, max_duration_minutes=5)
    
    goal = "Auditing and optimizing Facebook Enterprise Full-stack Architecture: ensuring robust WebSocket error recovery, SQLite connection pooling, cursor-based pagination, and zero-trust security."
    
    print(f"\n🚀 [5-Minute Sustained Session Started] Goal: {goal}")
    print("⏳ System will run continuously for 5 full minutes without early stopping...\n")
    
    async def progress_callback(iteration, res):
        print(f"🔄 [Minute/Iteration {iteration}] Confidence: {res.confidence} | Success: {res.success}")

    result = await manager.execute_deep_reasoning_session(goal, refinement_callback=progress_callback)
    
    print("\n" + "="*70)
    print("✨ [5-MINUTE SUSTAINED DEEP REASONING SESSION COMPLETED]")
    print("="*70)
    print(f"Total Iterations : {result['total_iterations']}")
    print(f"Final Confidence : {result['confidence']}")
    print(f"Duration         : {result['duration_seconds']}s")
    print(f"\n📄 Final Audited Enterprise Architecture Blueprint:\n\n{result['best_output']}")
    print("="*70)
    
    await orch.shutdown()

if __name__ == "__main__":
    asyncio.run(main())
