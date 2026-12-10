"""
Example Script: How to use Continuous Deep Reasoning Manager in Cognitive Mesh Ultimate
Run this script to initiate a sustained multi-minute deep reasoning and self-healing session.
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

async def run_deep_reasoning_task(goal: str, minutes: int = 5):
    print(f"🧠 Initializing Cognitive Mesh Core for Deep Reasoning...")
    
    brain = MetaBrain(api_base=settings.base_url, api_key=settings.api_key, model=settings.model_id)
    scheduler = Scheduler(max_concurrency=4)
    factory = AgentFactory(api_base=settings.base_url, api_key=settings.api_key, model=settings.model_id)
    
    data_dir = root_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    state_mgr = StateManager(db_path=data_dir / "deep_reasoning_session.db")
    
    orch = Orchestrator(brain, scheduler, factory, state_mgr)
    await orch.initialize()
    
    manager = ContinuousDeepReasoningManager(orch, max_duration_minutes=minutes)
    
    print(f"🚀 Starting sustained deep reasoning session for goal: '{goal}' (Duration: {minutes} minutes)...")
    print("⏳ System will continuously think, debate, test, and self-heal until peak confidence is reached.\n")
    
    result = await manager.execute_deep_reasoning_session(goal)
    
    print("\n" + "="*60)
    print("✨ [CONTINUOUS DEEP REASONING SESSION COMPLETE]")
    print("="*60)
    print(f"Status Success : {result['success']}")
    print(f"Confidence     : {result['confidence']}")
    print(f"Total Iterations: {result['total_iterations']}")
    print(f"Duration       : {result['duration_seconds']} seconds")
    print("\n📄 Best Synthesized Output:\n")
    print(result['best_output'])
    print("="*60)
    
    await orch.shutdown()

if __name__ == "__main__":
    goal_query = sys.argv[1] if len(sys.argv) > 1 else "Thiết kế hệ thống AI Agent phân tán chịu tải cao với kiến trúc Event-Driven"
    duration = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    
    try:
        asyncio.run(run_deep_reasoning_task(goal_query, minutes=duration))
    except KeyboardInterrupt:
        print("\n👋 Deep reasoning session cancelled by user.")
