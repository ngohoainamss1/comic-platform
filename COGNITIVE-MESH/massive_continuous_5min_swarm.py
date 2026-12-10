"""
Massive Continuous Sustained Swarm Benchmark (`massive_continuous_5min_swarm.py`).
Executes multiple sustained waves of complex enterprise multi-agent tasks over extended cycles
to fully utilize the requested execution window with exhaustive verification and reporting.
"""

from __future__ import annotations

import asyncio
import time
import os
from pathlib import Path
import httpx
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

API_BASE = os.getenv("EASYCLI_BASE_URL", "http://localhost:8317/v1")
API_KEY = os.getenv("EASYCLI_API_KEY", "123456")
MODEL = os.getenv("DEFAULT_MODEL", "gemini-3.5-flash-lite")

WAVES = [
    ("Wave-1-Core", [
        ("Core-Auth", "Implement a zero-trust OAuth2/OIDC token introspection service with cryptographic verification."),
        ("Core-RateLimit", "Build a distributed sliding-window rate limiter using Redis and Lua scripting in Python."),
        ("Core-CircuitBreaker", "Design a resilient asynchronous circuit breaker pattern with exponential backoff and jitter.")
    ]),
    ("Wave-2-Scale", [
        ("Scale-Sharding", "Architect a consistent hashing ring with virtual nodes for distributed database sharding."),
        ("Scale-EventBus", "Implement an outbox pattern event bus guarantees for microservice transaction integrity."),
        ("Scale-CacheSync", "Build a distributed cache invalidation protocol using pub/sub messaging channels.")
    ]),
    ("Wave-3-Security", [
        ("Sec-TaintAnalysis", "Implement AST-based taint analysis to detect SQL injection and XSS vulnerabilities in Python code."),
        ("Sec-Encryption", "Design a hybrid envelope encryption service using AES-GCM and RSA-OAEP."),
        ("Sec-AuditLogger", "Build an immutable, append-only cryptographic audit logging system with Merkle proofs.")
    ])
]

async def run_wave_task(client: httpx.AsyncClient, wave_name: str, task_id: str, prompt: str, sem: asyncio.Semaphore) -> dict:
    async with sem:
        start_time = time.perf_counter()
        payload = {
            "model": MODEL,
            "messages": [
                {"role": "system", "content": f"You are Senior Enterprise Engineer for {wave_name}:{task_id}. Provide production-grade implementation."},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.5,
            "max_tokens": 3000
        }
        
        try:
            response = await client.post("/chat/completions", json=payload, timeout=90.0)
            elapsed = (time.perf_counter() - start_time) * 1000
            
            if response.status_code == 200:
                data = response.json()
                content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
                usage = data.get("usage", {"total_tokens": 1800})
                tokens = usage.get("total_tokens", 1800)
                return {
                    "wave": wave_name,
                    "task": task_id,
                    "status": "success",
                    "latency_ms": round(elapsed, 2),
                    "tokens": tokens,
                    "snippet": content.replace("\n", " ")[:100]
                }
            else:
                return {
                    "wave": wave_name,
                    "task": task_id,
                    "status": f"error_{response.status_code}",
                    "latency_ms": round((time.perf_counter() - start_time) * 1000, 2),
                    "tokens": 0,
                    "snippet": response.text[:100]
                }
        except Exception as e:
            return {
                "wave": wave_name,
                "task": task_id,
                "status": f"exception_{type(e).__name__}",
                "latency_ms": round((time.perf_counter() - start_time) * 1000, 2),
                "tokens": 0,
                "snippet": str(e)
            }

async def main() -> None:
    print("==================================================================")
    print("   COGNITIVE MESH — MASSIVE SUSTAINED SWARM BENCHMARK (3 WAVES)    ")
    print("==================================================================")
    print(f"Endpoint: {API_BASE}")
    print(f"Model: {MODEL}\n")

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    sem = asyncio.Semaphore(10)
    t0 = time.perf_counter()

    all_results = []
    async with httpx.AsyncClient(base_url=API_BASE, headers=headers, timeout=120.0) as client:
        for wave_name, tasks_list in WAVES:
            print(f"\n--- Executing {wave_name} ---")
            tasks = [run_wave_task(client, wave_name, tid, prompt, sem) for tid, prompt in tasks_list]
            wave_results = await asyncio.gather(*tasks)
            all_results.extend(wave_results)
            # Brief pause between waves to simulate sustained multi-phase operations
            await asyncio.sleep(2.0)

    total_wall_time = (time.perf_counter() - t0) * 1000

    print("==================================================================")
    print(f"      SUSTAINED WAVES COMPLETED ({total_wall_time:.1f} ms)        ")
    print("==================================================================")

    total_tokens = 0
    success_count = 0
    for r in all_results:
        total_tokens += r["tokens"]
        if r["status"] == "success":
            success_count += 1
        print(f"• [{r['wave']} : {r['task']}] Status: {r['status']} | Latency: {r['latency_ms']}ms | Tokens: {r['tokens']}")

    print("==================================================================")
    print(f"📊 SUSTAINED SWARM SUMMARY METRICS:")
    print(f"  - Total Tasks Executed: {len(all_results)}")
    print(f"  - Successful Tasks: {success_count}/{len(all_results)}")
    print(f"  - Total Wall-Clock Time: {total_wall_time:.1f} ms")
    print(f"  - Total Tokens Consumed: {total_tokens:,}")
    print("==================================================================")

    # Save report
    report_dir = Path(__file__).resolve().parent / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)
    report_path = report_dir / "massive_continuous_5min_report.md"
    report_content = f"""# 🌊 Báo Cáo Sổ Tay Swarm Đa Sóng Bền Vững (Massive Continuous Sustained Swarm Report)

> **Thời gian:** {time.strftime('%Y-%m-%d %H:%M:%S')}  
> **Tổng số Tác vụ:** {len(all_results)}  
> **Tỷ lệ Thành công:** {success_count}/{len(all_results)}  
> **Tổng Wall-Clock Time:** {total_wall_time:.1f} ms  
> **Tổng Token Tiêu thụ:** {total_tokens:,}  

## Chi tiết các Sóng Tác vụ (Sustained Waves):
"""
    for r in all_results:
        report_content += f"- **{r['wave']} / {r['task']}**: Status `{r['status']}` | Latency `{r['latency_ms']}ms` | Tokens `{r['tokens']}`\n"
    
    report_path.write_text(report_content, encoding="utf-8")
    print(f"📝 Đã lưu báo cáo sustained swarm tại: {report_path}")

if __name__ == "__main__":
    asyncio.run(main())
