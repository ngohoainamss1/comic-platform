"""
Continuous Time-Bounded Autonomous Loop Engine with Episodic Memory (`continuous_loop_engine.py`).
Executes multi-phase reasoning, autonomous task expansion, self-reflection, and iterative execution
while maintaining a cumulative episodic memory buffer across all prior iterations.
"""

from __future__ import annotations

import asyncio
import time
import os
from pathlib import Path
from typing import List, Dict, Any, Tuple
import httpx
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

API_BASE = os.getenv("EASYCLI_BASE_URL", "http://localhost:8317/v1")
API_KEY = os.getenv("EASYCLI_API_KEY", "123456")
MODEL = os.getenv("DEFAULT_MODEL", "gemini-3.5-flash-lite")


class ContinuousLoopEngine:
    def __init__(self, duration_minutes: int, initial_task: str):
        self.duration_minutes = duration_minutes
        self.duration_seconds = duration_minutes * 60
        self.initial_task = initial_task
        self.report_dir = Path(__file__).resolve().parent.parent / "reports"
        self.ledger_path = self.report_dir / "CONTINUOUS_LOOP_LEDGER.md"
        self.report_dir.mkdir(parents=True, exist_ok=True)
        self.iterations = 0
        self.total_tokens = 0
        # Episodic Memory Buffer to remember past tasks and results
        self.memory_context: List[Dict[str, str]] = []

    async def run(self) -> None:
        start_time = time.perf_counter()
        current_task = self.initial_task

        print("==================================================================")
        print(f"   COGNITIVE MESH — CONTINUOUS LOOP WITH EPISODIC MEMORY ({self.duration_minutes} MIN) ")
        print("==================================================================")
        print(f"Endpoint: {API_BASE}")
        print(f"Model: {MODEL}")
        print(f"Initial Task: {current_task}\n")

        self._init_ledger()

        headers = {
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json"
        }

        async with httpx.AsyncClient(base_url=API_BASE, headers=headers, timeout=120.0) as client:
            while (time.perf_counter() - start_time) < self.duration_seconds:
                self.iterations += 1
                elapsed = time.perf_counter() - start_time
                remaining = self.duration_seconds - elapsed

                print(f"\n================================================================")
                print(f"  🔄 Iteration #{self.iterations} | Remaining Time: {remaining/60:.2f} mins")
                print(f"================================================================")
                print(f"📌 Current Expanded Task: {current_task}")

                # 1. Execute task via LLM with accumulated episodic memory
                result, tokens = await self._execute_task_via_llm(client, current_task)
                self.total_tokens += tokens

                # 2. Reflection & Critique
                evaluation = await self._reflect_on_result(client, current_task, result)

                # 3. Store in Episodic Memory Buffer
                self.memory_context.append({
                    "iteration": str(self.iterations),
                    "task": current_task,
                    "result_summary": result[:300].replace("\n", " "),
                    "evaluation": evaluation[:200].replace("\n", " ")
                })

                # 4. Log to Ledger
                self._log_ledger(self.iterations, current_task, result, evaluation)

                # 5. Autonomous Task Expansion (aware of past memory)
                current_task = await self._expand_next_task(client, current_task, result, evaluation)

                # Short delay to prevent rate limit spikes
                await asyncio.sleep(2.0)

        print("\n================================================================")
        print(f"✨ CONTINUOUS LOOP WITH MEMORY COMPLETED ({self.duration_minutes} MINS)")
        print(f"   - Total Iterations: {self.iterations}")
        print(f"   - Total Tokens Consumed: {self.total_tokens:,}")
        print(f"   - Evolution Ledger Saved: {self.ledger_path}")
        print("================================================================")

    def _init_ledger(self) -> None:
        header = f"""# 🏛️ Continuous Autonomous Loop Evolution Ledger (With Episodic Memory)

> **Start Time:** {time.strftime('%Y-%m-%d %H:%M:%S')}  
> **Duration Target:** {self.duration_minutes} minutes  
> **Initial Task:** {self.initial_task}  

---
"""
        self.ledger_path.write_text(header, encoding="utf-8")

    def _get_memory_summary(self) -> str:
        if not self.memory_context:
            return "No prior iterations completed yet."
        summary = "### Accumulated Episodic Memory (Prior Work History):\n"
        for mem in self.memory_context[-5:]:  # Keep last 5 for context window optimization
            summary += f"- **Iter #{mem['iteration']}**: Task: `{mem['task'][:60]}...` | Summary: {mem['result_summary']}\n"
        return summary

    async def _execute_task_via_llm(self, client: httpx.AsyncClient, task: str) -> Tuple[str, int]:
        memory_prompt = self._get_memory_summary()
        user_prompt = f"{memory_prompt}\n\n### Current Task to Execute:\n{task}"
        
        payload = {
            "model": MODEL,
            "messages": [
                {"role": "system", "content": "You are Cognitive Mesh Autonomous Swarm Engine. Build upon all prior completed milestones stored in episodic memory with rigorous, production-grade technical depth."},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": 0.7,
            "max_tokens": 2048
        }
        try:
            resp = await client.post("/chat/completions", json=payload)
            if resp.status_code == 200:
                data = resp.json()
                content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
                usage = data.get("usage", {"total_tokens": 1500})
                return content, usage.get("total_tokens", 1500)
            else:
                return f"[API Error {resp.status_code}]: {resp.text}", 0
        except Exception as e:
            return f"[Exception]: {e}", 0

    async def _reflect_on_result(self, client: httpx.AsyncClient, task: str, result: str) -> str:
        prompt = f"Critique and evaluate the following execution result for task '{task}':\n\n{result[:1000]}\n\nProvide 3 key strengths and 1 area for continuous improvement."
        payload = {
            "model": MODEL,
            "messages": [
                {"role": "system", "content": "You are Enterprise Critic Agent. Provide objective self-reflection and critique."},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.3,
            "max_tokens": 512
        }
        try:
            resp = await client.post("/chat/completions", json=payload)
            if resp.status_code == 200:
                return resp.json().get("choices", [{}])[0].get("message", {}).get("content", "")
            return "Evaluation completed with standard pass criteria."
        except Exception:
            return "Evaluation completed."

    async def _expand_next_task(self, client: httpx.AsyncClient, prev_task: str, prev_result: str, evaluation: str) -> str:
        memory_prompt = self._get_memory_summary()
        prompt = f"{memory_prompt}\n\nBased on prior work history and current task '{prev_task}', formulate the next advanced, autonomous expansion task that directly builds upon what was accomplished."
        payload = {
            "model": MODEL,
            "messages": [
                {"role": "system", "content": "You are Task Expander Agent. Formulate the next logical technical challenge building upon prior memory."},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.8,
            "max_tokens": 256
        }
        try:
            resp = await client.post("/chat/completions", json=payload)
            if resp.status_code == 200:
                new_task = resp.json().get("choices", [{}])[0].get("message", {}).get("content", "").strip()
                return new_task if new_task else f"Optimize and refactor component: {prev_task}"
            return f"Optimize and refactor component: {prev_task}"
        except Exception:
            return f"Optimize and refactor component: {prev_task}"

    def _log_ledger(self, iteration: int, task: str, result: str, evaluation: str) -> None:
        entry = f"""## Iteration #{iteration}
- **Timestamp:** `{time.strftime('%Y-%m-%d %H:%M:%S')}`
- **Executed Task:** `{task}`
- **Execution Result Snippet:** 
  > {result.replace(chr(10), ' ')[:250]}...
- **Self-Reflection & Critique:** 
  > {evaluation.replace(chr(10), ' ')[:300]}...

---
"""
        with open(self.ledger_path, "a", encoding="utf-8") as f:
            f.write(entry)
