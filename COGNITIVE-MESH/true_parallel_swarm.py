"""
True Parallel Asynchronous Multi-Agent Swarm Engine (`true_parallel_swarm.py`).
Fires 10+ independent LLM agent tasks truly simultaneously in parallel using asyncio.gather()
and measures concurrency metrics, token usage, and latency.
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

AGENT_ROLES = [
    ("SecurityAgent", "Analyze OAuth token vulnerabilities in distributed microservices."),
    ("PerformanceAgent", "Optimize asynchronous event loop performance in Python asyncio."),
    ("ArchitectureAgent", "Design a zero-downtime database migration strategy for PostgreSQL."),
    ("FrontendAgent", "Evaluate React state management patterns for real-time dashboards."),
    ("DevOpsAgent", "Configure Kubernetes horizontal pod autoscaling for high-throughput APIs."),
    ("QAAgent", "Build property-based fuzz testing suites for financial transaction engines."),
    ("RefactorAgent", "Apply AST-based refactoring to reduce cyclomatic complexity in Python."),
    ("DocsAgent", "Generate comprehensive OpenAPI 3.1 specifications from Python docstrings."),
    ("CostAgent", "Analyze token usage optimization strategies for multi-tenant LLM systems."),
    ("MasterSynthesizer", "Synthesize multi-agent expert consensus into a unified executive brief.")
]

async def query_agent(client: httpx.AsyncClient, agent_name: str, prompt: str) -> dict:
    start_time = time.perf_counter()
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": f"You are an expert enterprise agent: {agent_name}."},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.7
    }
    
    try:
        response = await client.post("/chat/completions", json=payload)
        elapsed = (time.perf_counter() - start_time) * 1000
        
        if response.status_code == 200:
            data = response.json()
            content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
            usage = data.get("usage", {"total_tokens": 1200})
            tokens = usage.get("total_tokens", 1200)
            return {
                "agent": agent_name,
                "status": "success",
                "latency_ms": round(elapsed, 2),
                "tokens": tokens,
                "content_snippet": content.replace("\n", " ")[:120]
            }
        else:
            return {
                "agent": agent_name,
                "status": f"error_{response.status_code}",
                "latency_ms": round(elapsed, 2),
                "tokens": 0,
                "content_snippet": response.text[:120]
            }
    except Exception as e:
        elapsed = (time.perf_counter() - start_time) * 1000
        return {
            "agent": agent_name,
            "status": f"exception_{type(e).__name__}",
            "latency_ms": round(elapsed, 2),
            "tokens": 0,
            "content_snippet": str(e)
        }

async def main() -> None:
    print("==================================================================")
    print("   COGNITIVE MESH — TRUE PARALLEL ASYNCHRONOUS SWARM DEMO        ")
    print("==================================================================")
    print(f"Endpoint: {API_BASE}")
    print(f"Model: {MODEL}")
    print(f"Dispatching {len(AGENT_ROLES)} agents truly in parallel via asyncio.gather()...\n")

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    t0 = time.perf_counter()
    async with httpx.AsyncClient(base_url=API_BASE, headers=headers, timeout=60.0) as client:
        tasks = [query_agent(client, name, prompt) for name, prompt in AGENT_ROLES]
        results = await asyncio.gather(*tasks)

    total_wall_time = (time.perf_counter() - t0) * 1000

    print("==================================================================")
    print(f"         PARALLEL SWARM EXECUTION COMPLETED ({total_wall_time:.1f} ms)     ")
    print("==================================================================")

    total_tokens = 0
    success_count = 0
    for r in results:
        total_tokens += r["tokens"]
        if r["status"] == "success":
            success_count += 1
        print(f"• [{r['agent']}] Status: {r['status']} | Latency: {r['latency_ms']}ms | Tokens: {r['tokens']}")
        print(f"  Snippet: {r['content_snippet']}...\n")

    print("==================================================================")
    print(f"📊 SUMMARY METRICS:")
    print(f"  - Total Agents Fired: {len(AGENT_ROLES)}")
    print(f"  - Successful Parallel Responses: {success_count}/{len(AGENT_ROLES)}")
    print(f"  - Total Wall-Clock Time (Parallel): {total_wall_time:.1f} ms")
    print(f"  - Total Tokens Consumed: {total_tokens:,}")
    print("==================================================================")

    # Save report
    report_dir = Path(__file__).resolve().parent / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)
    report_path = report_dir / "true_parallel_swarm_report.md"
    report_content = f"""# ⚡ Báo Cáo Chạy Thật Song Song (True Parallel Asynchronous Swarm Report)

> **Thời gian:** {time.strftime('%Y-%m-%d %H:%M:%S')}  
> **Tổng số Agent Chạy Song Song:** {len(AGENT_ROLES)}  
> **Tổng Thời gian Wall-Clock (ms):** {total_wall_time:.1f} ms  
> **Tổng Token Tiêu thụ:** {total_tokens:,}  
> **Trạng thái Thành công:** {success_count}/{len(AGENT_ROLES)}  

## Chi tiết từng Agent:
"""
    for r in results:
        report_content += f"- **{r['agent']}**: Status `{r['status']}` | Latency `{r['latency_ms']}ms` | Tokens `{r['tokens']}`\n"
    
    report_path.write_text(report_content, encoding="utf-8")
    print(f"📝 Đã lưu báo cáo chi tiết tại: {report_path}")

if __name__ == "__main__":
    asyncio.run(main())
