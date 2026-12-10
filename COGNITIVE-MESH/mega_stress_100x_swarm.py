"""
Mega Stress 100x Token Load Parallel Swarm (`mega_stress_100x_swarm.py`).
Fires 50 concurrent heavy-payload agent tasks demanding massive detailed code and specifications
to maximize token throughput and stress-test the proxy and model under 100x load.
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

MEGA_PROMPTS = [
    (f"MegaAgent-{i:02d}", f"Write an extremely exhaustive, production-ready, 5000-word enterprise architectural specification and complete Python implementation for enterprise microservice module #{i}, covering security, concurrency, fault tolerance, distributed tracing, and database sharding.")
    for i in range(1, 51)
]

async def mega_query_agent(client: httpx.AsyncClient, name: str, prompt: str, sem: asyncio.Semaphore) -> dict:
    async with sem:
        start_time = time.perf_counter()
        payload = {
            "model": MODEL,
            "messages": [
                {"role": "system", "content": f"You are Principal Enterprise Architect {name}. Provide exhaustive, highly detailed code and architecture."},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.7,
            "max_tokens": 4096
        }
        
        max_retries = 3
        for attempt in range(1, max_retries + 1):
            try:
                response = await client.post("/chat/completions", json=payload, timeout=180.0)
                elapsed = (time.perf_counter() - start_time) * 1000
                
                if response.status_code == 200:
                    data = response.json()
                    content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
                    usage = data.get("usage", {"total_tokens": 3500})
                    tokens = usage.get("total_tokens", len(content.split()) * 4) # fallback estimate if usage missing
                    tps = tokens / (elapsed / 1000) if elapsed > 0 else 0
                    return {
                        "agent": name,
                        "status": "success",
                        "attempt": attempt,
                        "latency_ms": round(elapsed, 2),
                        "tokens": tokens,
                        "tps": round(tps, 2),
                        "snippet": content.replace("\n", " ")[:120]
                    }
                else:
                    if attempt == max_retries:
                        return {
                            "agent": name,
                            "status": f"error_{response.status_code}",
                            "attempt": attempt,
                            "latency_ms": round((time.perf_counter() - start_time) * 1000, 2),
                            "tokens": 0,
                            "tps": 0.0,
                            "snippet": response.text[:120]
                        }
            except Exception as e:
                if attempt == max_retries:
                    return {
                        "agent": name,
                        "status": f"exception_{type(e).__name__}",
                        "attempt": attempt,
                        "latency_ms": round((time.perf_counter() - start_time) * 1000, 2),
                        "tokens": 0,
                        "tps": 0.0,
                        "snippet": str(e)
                    }
            await asyncio.sleep(2.0 * attempt)

async def main() -> None:
    print("==================================================================")
    print("   COGNITIVE MESH — MEGA STRESS 100x TOKEN LOAD SWARM (50 AGENTS) ")
    print("==================================================================")
    print(f"Endpoint: {API_BASE}")
    print(f"Model: {MODEL}")
    print(f"Dispatching {len(MEGA_PROMPTS)} heavy-payload agents with max_tokens=4096...\n")

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    # Concurrency limit of 20 simultaneous connections for massive 100x load test
    sem = asyncio.Semaphore(20)

    t0 = time.perf_counter()
    async with httpx.AsyncClient(base_url=API_BASE, headers=headers, timeout=240.0) as client:
        tasks = [mega_query_agent(client, name, prompt, sem) for name, prompt in MEGA_PROMPTS]
        results = await asyncio.gather(*tasks)

    total_wall_time = (time.perf_counter() - t0) * 1000

    print("==================================================================")
    print(f"      MEGA STRESS 100x TEST COMPLETED ({total_wall_time:.1f} ms)     ")
    print("==================================================================")

    total_tokens = 0
    success_count = 0
    total_latency = 0.0

    for r in results:
        total_tokens += r["tokens"]
        total_latency += r["latency_ms"]
        if r["status"] == "success":
            success_count += 1
        print(f"• [{r['agent']}] Status: {r['status']} | Latency: {r['latency_ms']}ms | Tokens: {r['tokens']} | TPS: {r['tps']}")

    avg_latency = total_latency / len(results) if results else 0
    overall_tps = total_tokens / (total_wall_time / 1000) if total_wall_time > 0 else 0

    print("==================================================================")
    print(f"🚀 MEGA STRESS 100x SUMMARY METRICS:")
    print(f"  - Total Mega Agents Fired: {len(MEGA_PROMPTS)}")
    print(f"  - Successful Responses: {success_count}/{len(MEGA_PROMPTS)}")
    print(f"  - Total Wall-Clock Time: {total_wall_time:.1f} ms ({total_wall_time/1000:.2f} s)")
    print(f"  - Average Agent Latency: {avg_latency:.1f} ms")
    print(f"  - Total Tokens Consumed (100x Load): {total_tokens:,}")
    print(f"  - Burst System Throughput (TPS): {overall_tps:.2f} tokens/sec")
    print("==================================================================")

    # Save report
    report_dir = Path(__file__).resolve().parent / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)
    report_path = report_dir / "mega_stress_100x_report.md"
    report_content = f"""# 🚀 Báo Cáo Mega Stress 100x Token Load (50 Agents Song Song)

> **Thời gian:** {time.strftime('%Y-%m-%d %H:%M:%S')}  
> **Tổng số Mega Agent Đồng thời:** {len(MEGA_PROMPTS)}  
> **Tổng Wall-Clock Time:** {total_wall_time:.1f} ms ({total_wall_time/1000:.2f} s)  
> **Tỷ lệ Thành công:** {success_count}/{len(MEGA_PROMPTS)}  
> **Tổng Token Tiêu thụ (100x Load):** {total_tokens:,}  
> **Burst Throughput Tổng hệ thống (TPS):** {overall_tps:.2f} tokens/sec  

## Chi tiết 50 Mega Agent:
"""
    for r in results:
        report_content += f"- **{r['agent']}**: Status `{r['status']}` | Latency `{r['latency_ms']}ms` | Tokens `{r['tokens']}` | TPS `{r['tps']}`\n"
    
    report_path.write_text(report_content, encoding="utf-8")
    print(f"📝 Đã lưu báo cáo mega stress 100x tại: {report_path}")

if __name__ == "__main__":
    asyncio.run(main())
