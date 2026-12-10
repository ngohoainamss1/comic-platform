"""
Run a multi-iteration Deep Reasoning Session using ContinuousDeepReasoningManager
for architectural synthesis of a Distributed High-Scale Social Media Platform.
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
    print("🧠 [Continuous Deep Reasoning] Initializing Swarm Multi-Agent Core...")
    brain = MetaBrain(api_base=settings.base_url, api_key=settings.api_key, model=settings.model_id)
    scheduler = Scheduler(max_concurrency=4)
    factory = AgentFactory(api_base=settings.base_url, api_key=settings.api_key, model=settings.model_id)
    
    data_dir = root_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    state_mgr = StateManager(db_path=data_dir / "deep_reasoning_live.db")
    
    orch = Orchestrator(brain, scheduler, factory, state_mgr)
    await orch.initialize()
    
    # Run a deep reasoning session (configured for high-rigor iterations)
    manager = ContinuousDeepReasoningManager(orch, max_duration_minutes=2) # 2-minute deep session
    
    goal = "Thiết kế kiến trúc hệ thống Mạng xã hội phân tán chịu tải cao (High-Scale Distributed Social Media Platform) với Event-Driven Microservices, Cursor-based Pagination, WebSocket Real-time Feed, và Zero-Trust Security."
    
    print(f"\n🚀 [Deep Reasoning Started] Goal: {goal}")
    print("⏳ System is running continuous iterations, multi-agent debates, and self-healing validation...\n")
    
    async def progress_callback(iteration, res):
        print(f"🔄 [Iteration {iteration}] Confidence: {res.confidence} | Success: {res.success}")

    result = await manager.execute_deep_reasoning_session(goal, refinement_callback=progress_callback)
    
    print("\n" + "="*70)
    print("✨ [DEEP REASONING SESSION FINISHED SUCCESSFULLY]")
    print("="*70)
    print(f"Total Iterations : {result['total_iterations']}")
    print(f"Final Confidence : {result['confidence']}")
    print(f"Duration         : {result['duration_seconds']}s")
    print(f"\n📄 Synthesized Enterprise Architecture Blueprint:\n\n{result['best_output']}")
    print("="*70)
    
    await orch.shutdown()

if __name__ == "__main__":
    asyncio.run(main())
