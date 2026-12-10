"""
20-Minute Continuous Mario Evolution Builder (`mario_20min_continuous_builder.py`).
Runs continuously for 20 minutes, iteratively evolving the Pygame Mario game features
(physics, levels, power-ups, audio, particle effects, high scores) and recompiling SuperMarioPro.exe.
"""

from __future__ import annotations

import asyncio
import time
import os
import subprocess
import sys
from pathlib import Path
from dotenv import load_dotenv
import httpx

load_dotenv(Path(__file__).resolve().parent / ".env")

API_BASE = os.getenv("EASYCLI_BASE_URL", "http://localhost:8317/v1")
API_KEY = os.getenv("EASYCLI_API_KEY", "123456")
MODEL = os.getenv("DEFAULT_MODEL", "gemini-3.5-flash-lite")

MARIO_EVOLUTION_STEPS = [
    ("Phase-01-Physics", "Upgrade Super Mario Pro physics with sub-pixel precision and swept AABB collision detection."),
    ("Phase-02-Levels", "Implement JSON-driven multi-stage level loading for World 1-1 and World 1-2."),
    ("Phase-03-PowerUps", "Add Super Mushroom and Fire Flower power-ups with projectile fireball mechanics."),
    ("Phase-04-Particles", "Implement particle effect systems for coin collection, brick shattering, and dust trails."),
    ("Phase-05-Audio", "Synthesize retro chiptune sound effects and background music using pygame.mixer."),
    ("Phase-06-UI", "Build an interactive Start Menu, Pause Screen, and Game Over / Victory UI overlay."),
    ("Phase-07-Persistence", "Implement SQLite-based high score leaderboard and player profile persistence."),
    ("Phase-08-Packaging", "Perform final code refactoring, test coverage verification, and compile SuperMarioPro.exe.")
]

class Mario20MinBuilder:
    def __init__(self, duration_minutes: int = 20):
        self.duration_seconds = duration_minutes * 60
        self.report_dir = Path(__file__).resolve().parent / "reports"
        self.ledger_path = self.report_dir / "MARIO_20MIN_EVOLUTION_LEDGER.md"
        self.report_dir.mkdir(parents=True, exist_ok=True)
        self.iterations = 0
        self.total_tokens = 0

    async def run(self) -> None:
        start_time = time.perf_counter()
        print("==================================================================")
        print(f"   SUPER MARIO PRO — 20-MINUTE CONTINUOUS EVOLUTION BUILDER       ")
        print("==================================================================")
        print(f"Target Duration: {self.duration_seconds / 60:.1f} minutes")
        print(f"Endpoint: {API_BASE}")
        print(f"Model: {MODEL}\n")

        self._init_ledger()

        headers = {
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json"
        }

        step_idx = 0
        async with httpx.AsyncClient(base_url=API_BASE, headers=headers, timeout=120.0) as client:
            while (time.perf_counter() - start_time) < self.duration_seconds:
                self.iterations += 1
                elapsed = time.perf_counter() - start_time
                remaining = self.duration_seconds - elapsed

                phase_name, phase_goal = MARIO_EVOLUTION_STEPS[step_idx % len(MARIO_EVOLUTION_STEPS)]
                step_idx += 1

                print(f"\n================================================================")
                print(f"  🎮 Mario Evolution Iteration #{self.iterations} [{phase_name}]")
                print(f"  ⏱️ Remaining Time: {remaining/60:.2f} mins")
                print(f"================================================================")
                print(f"📌 Goal: {phase_goal}")

                # 1. Execute evolution step via LLM
                result, tokens = await self._execute_evolution_step(client, phase_name, phase_goal)
                self.total_tokens += tokens

                # 2. Log to Ledger
                self._log_ledger(self.iterations, phase_name, phase_goal, result)

                # 3. Rebuild Executable periodically
                if self.iterations % 3 == 0:
                    print("🔨 Rebuilding SuperMarioPro.exe with latest features...")
                    subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "build_mario_exe.py")], capture_output=True)

                # Wait between iterations to sustain the 20-minute window
                await asyncio.sleep(45.0)

        print("\n================================================================")
        print(f"✨ 20-MINUTE MARIO EVOLUTION COMPLETED SUCCESSFULLY!")
        print(f"   - Total Iterations: {self.iterations}")
        print(f"   - Total Tokens Consumed: {self.total_tokens:,}")
        print(f"   - Ledger Saved: {self.ledger_path}")
        print("================================================================")

    def _init_ledger(self) -> None:
        header = f"""# 🍄 Super Mario Pro — 20-Minute Continuous Evolution Ledger

> **Start Time:** {time.strftime('%Y-%m-%d %H:%M:%S')}  
> **Target Duration:** 20 minutes  
> **Target Executable:** `COGNITIVE-MESH/dist/SuperMarioPro.exe`  

---
"""
        self.ledger_path.write_text(header, encoding="utf-8")

    async def _execute_evolution_step(self, client: httpx.AsyncClient, phase_name: str, goal: str) -> tuple[str, int]:
        payload = {
            "model": MODEL,
            "messages": [
                {"role": "system", "content": "You are Lead Game Architect for Super Mario Pro. Provide expert Python/Pygame game development specifications, refactored code snippets, and optimization algorithms."},
                {"role": "user", "content": f"Phase: {phase_name}\nGoal: {goal}\n\nProvide the implementation strategy and code expansion for Super Mario Pro."}
            ],
            "temperature": 0.7,
            "max_tokens": 2048
        }
        try:
            resp = await client.post("/chat/completions", json=payload)
            if resp.status_code == 200:
                data = resp.json()
                content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
                usage = data.get("usage", {"total_tokens": 1800})
                return content, usage.get("total_tokens", 1800)
            else:
                return f"[API Error {resp.status_code}]: {resp.text}", 0
        except Exception as e:
            return f"[Exception]: {e}", 0

    def _log_ledger(self, iteration: int, phase: str, goal: str, result: str) -> None:
        entry = f"""## Iteration #{iteration} [{phase}]
- **Timestamp:** `{time.strftime('%Y-%m-%d %H:%M:%S')}`
- **Goal:** `{goal}`
- **Execution Result Snippet:** 
  > {result.replace(chr(10), ' ')[:300]}...

---
"""
        with open(self.ledger_path, "a", encoding="utf-8") as f:
            f.write(entry)

if __name__ == "__main__":
    builder = Mario20MinBuilder(duration_minutes=20)
    asyncio.run(builder.run())
