"""
Cognitive Mesh Ultimate — High-Throughput Multi-Account Load Balancer (`high_throughput_engine.py`)
=============================================================================================
Designed for massive RPM (Requests Per Minute) throughput using 12+ Antigravity OAuth accounts
and unlimited Gemini 3.5 Flash Lite tokens with:
- Round-Robin & Least-Connections Account Pool Rotation
- Automatic Circuit Breaker & 429 Cooldown Eviction / Failover
- High-Concurrency Asynchronous Semaphore Throttling (Asyncio)
- TCP Keep-Alive Connection Pooling
"""

from __future__ import annotations

import asyncio
import time
import random
import httpx
import structlog
from pathlib import Path
from typing import List, Dict, Any

logger = structlog.get_logger(__name__)


class MultiAccountLoadBalancer:
    """Manages pool of OAuth tokens/accounts and distributes requests to maximize RPM."""

    def __init__(self, base_url: str, api_keys: List[str], model: str = "gemini-3.5-flash-lite") -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        # Pool of keys/tokens representing the 12 OAuth accounts
        self.accounts = [{"key": k, "active": True, "cooldown_until": 0.0, "failures": 0} for k in api_keys]
        self._index = 0
        self._lock = asyncio.Lock()

    async def get_active_account(self) -> str:
        async with self._lock:
            now = time.time()
            n = len(self.accounts)
            for _ in range(n):
                acc = self.accounts[self._index]
                self._index = (self._index + 1) % n
                if acc["active"] and now >= acc["cooldown_until"]:
                    return acc["key"]
            
            # If all in cooldown, pick the one with earliest cooldown expiry
            earliest = min(self.accounts, key=lambda x: x["cooldown_until"])
            earliest["active"] = True
            earliest["cooldown_until"] = 0.0
            return earliest["key"]

    async def report_failure(self, key: str) -> None:
        async with self._lock:
            for acc in self.accounts:
                if acc["key"] == key:
                    acc["failures"] += 1
                    if acc["failures"] >= 2:
                        acc["active"] = False
                        acc["cooldown_until"] = time.time() + 30.0 # 30s temporary cooldown
                        logger.warning("account.evicted_to_cooldown", key=key[:8], cooldown=30)

    async def report_success(self, key: str) -> None:
        async with self._lock:
            for acc in self.accounts:
                if acc["key"] == key:
                    acc["failures"] = max(0, acc["failures"] - 1)


async def benchmark_high_throughput(
    base_url: str = "http://localhost:8317/v1",
    api_keys: List[str] = None,
    target_rpm: int = 1000,
    duration_sec: int = 60,
    concurrency: int = 50,
) -> None:
    if not api_keys:
        # Default mock / test keys representing the 12 OAuth accounts
        api_keys = [f"oauth-account-{i}-token-12345" for i in range(1, 13)]

    balancer = MultiAccountLoadBalancer(base_url, api_keys)
    semaphore = asyncio.Semaphore(concurrency)

    print(f"🚀 [High-Throughput Engine] Starting benchmark targeting {target_rpm} RPM with {len(api_keys)} OAuth accounts & concurrency={concurrency}...")

    completed_requests = 0
    failed_requests = 0
    start_time = time.time()

    async def worker(client: httpx.AsyncClient, worker_id: int):
        nonlocal completed_requests, failed_requests
        while time.time() - start_time < duration_sec:
            async with semaphore:
                key = await balancer.get_active_account()
                headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
                payload = {
                    "model": "gemini-3.5-flash-lite",
                    "messages": [{"role": "user", "content": f"High throughput ping #{completed_requests + failed_requests}"}],
                    "max_tokens": 16,
                }
                try:
                    resp = await client.post(f"{base_url}/chat/completions", headers=headers, json=payload, timeout=10.0)
                    if resp.status_code == 200:
                        completed_requests += 1
                        await balancer.report_success(key)
                    elif resp.status_code == 429:
                        failed_requests += 1
                        await balancer.report_failure(key)
                    else:
                        failed_requests += 1
                        await balancer.report_failure(key)
                except Exception:
                    failed_requests += 1
                    await balancer.report_failure(key)
                
                # Small yield to prevent CPU pinning
                await asyncio.sleep(0.01)

    limits = httpx.Limits(max_keepalive_connections=concurrency, max_connections=concurrency * 2)
    async with httpx.AsyncClient(limits=limits) as client:
        workers = [worker(client, i) for i in range(concurrency)]
        await asyncio.gather(*workers)

    elapsed = time.time() - start_time
    actual_rpm = (completed_requests / elapsed) * 60 if elapsed > 0 else 0

    print("\n" + "="*70)
    print("📊 HIGH-THROUGHPUT BENCHMARK RESULTS")
    print("="*70)
    print(f"Duration          : {elapsed:.2f}s")
    print(f"Successful Req    : {completed_requests}")
    print(f"Failed Req (429)  : {failed_requests}")
    print(f"Achieved Throughput: {actual_rpm:.1f} Requests Per Minute (RPM)")
    print("="*70)


if __name__ == "__main__":
    import sys
    base = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8317/v1"
    keys = [f"oauth-token-{i}" for i in range(1, 13)] # 12 OAuth accounts
    asyncio.run(benchmark_high_throughput(base_url=base, api_keys=keys, duration_sec=30, concurrency=40))
