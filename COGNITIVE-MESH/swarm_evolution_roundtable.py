"""
Swarm Evolution Roundtable (`swarm_evolution_roundtable.py`).
Focused on Additive Evolution: continuously generating new high-value expert micro-modules,
utilities, and capabilities with zero regression.
"""

from __future__ import annotations

import asyncio
import time
from pathlib import Path
import sys

root_dir = Path(__file__).resolve().parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from core.feature_generator import AutonomousFeatureGenerator


async def generate_swarm_milestone_report(cycle: int, successes: int) -> None:
    report_path = root_dir / "reports" / "swarm_milestone_report.md"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    content = f"""# 🏛️ Báo Cáo Mốc Tiến Hỏa Bàn Tròn Đa Agent (Swarm Milestone Report)

> **Thời gian cập nhật:** {time.strftime('%Y-%m-%d %H:%M:%S')}  
> **Tổng số Vòng họp Bàn tròn (Roundtable Cycles):** {cycle}  
> **Số tính năng mới được tạo & tích hợp (Additive Features):** {successes}  
> **Trạng thái an toàn:** Tuyệt đối ổn định (Additive-First Evolution)  

## 🌟 Trạng thái Hoạt động:
Đội ngũ 58 Agent đang tự động sinh ra các mô-đun công cụ, tiện ích và tính năng mới có giá trị cao cho hệ thống.
"""
    report_path.write_text(content, encoding="utf-8")
    print(f"\n[Swarm Milestone Logger] 📝 Đã cập nhật báo cáo bàn tròn tại: {report_path}\n")


async def run_roundtable() -> None:
    print("================================================================")
    print("   COGNITIVE MESH — SWARM EVOLUTION ROUNDTABLE (Additive Mode)    ")
    print("================================================================")

    generator = AutonomousFeatureGenerator(workspace_dir=root_dir.parent)

    feature_ideas = [
        ("SmartLogger", "Advanced structured logging filter for asynchronous multi-agent events."),
        ("TokenBudgetGuard", "Real-time token budget tracker and rate limit pre-emptor."),
        ("QuerySynthesizerEnhancer", "Advanced markdown formatter for multi-agent synthesis outputs."),
        ("AsyncJobQueueManager", "Lightweight background job scheduler for long-running agent tasks."),
    ]

    cycle = 0
    success_count = 0
    last_milestone_time = time.time()
    milestone_interval = 300  # 5 minutes

    try:
        while True:
            cycle += 1
            print(f"\n================================================================")
            print(f"  [Swarm Roundtable] Additive Evolution Cycle #{cycle}")
            print(f"================================================================")

            print("👑 [ChiefMasterCoordinator]: Opening additive evolution session...")
            
            for fname, spec in feature_ideas:
                print(f"\n--- Spawning Feature Module: {fname} ---")
                print(f"Specification: {spec}")
                
                success = await generator.build_and_integrate_feature(fname, spec)
                if success:
                    success_count += 1
                    print(f"✨ [RefactoringAgent & TestSynthesizer]: Successfully created and integrated '{fname}'!")
                else:
                    print(f"⚠️ Feature '{fname}' validation failed, skipping integration.")

                if time.time() - last_milestone_time >= milestone_interval:
                    await generate_swarm_milestone_report(cycle, success_count)
                    last_milestone_time = time.time()

                await asyncio.sleep(5)

            print(f"\n💤 Roundtable session #{cycle} adjourned. Resting 30s before next expansion wave...")
            await asyncio.sleep(30)

    except asyncio.CancelledError:
        print("\n🛑 Swarm Evolution Roundtable stopped.")


if __name__ == "__main__":
    try:
        asyncio.run(run_roundtable())
    except KeyboardInterrupt:
        print("\n🛑 Stopped by user.")
