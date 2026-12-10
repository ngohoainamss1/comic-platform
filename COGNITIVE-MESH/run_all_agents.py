"""
Swarm Runner: Dispatch ALL registered agents simultaneously to tackle a massive enterprise challenge.
"""

from __future__ import annotations

import asyncio
import time
from pathlib import Path
import sys

root_dir = Path(__file__).resolve().parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from config.settings import settings
from core.agent_factory import AgentFactory


async def run_swarm() -> None:
    print("==================================================")
    print("   COGNITIVE MESH — ALL AGENTS SWARM EXECUTION    ")
    print("==================================================")

    factory = AgentFactory(api_base=settings.base_url, api_key=settings.api_key, model=settings.model_id)
    await factory.initialize()

    agent_ids = factory.list_agents()
    print(f"\n[Swarm] Total registered agents in registry: {len(agent_ids)}")
    print(f"[Swarm] Agents: {agent_ids}\n")

    challenge = (
        "Evaluate the security, scalability, and architectural resilience of a global "
        "multitenant cloud-native SaaS platform processing 10 million requests per second."
    )

    print(f"[Swarm] Dispatching challenge simultaneously to all {len(agent_ids)} agents...\n")

    t0 = time.perf_counter()

    async def invoke_one(aid: str):
        instance = factory.create_agent(aid)
        try:
            start_one = time.perf_counter()
            res = await factory.run_agent(instance, challenge)
            latency = (time.perf_counter() - start_one) * 1000
            return aid, res.get("content", ""), res.get("tokens_used", 0), latency
        except Exception as e:
            return aid, f"[ERROR] {e}", 0, 0.0
        finally:
            factory.retire_agent(instance)

    # Run all agents in parallel
    results = await asyncio.gather(*(invoke_one(aid) for aid in agent_ids))

    elapsed = (time.perf_counter() - t0) * 1000

    print("==================================================")
    print(f"         SWARM EXECUTION COMPLETED ({elapsed:.1f} ms)       ")
    print("==================================================")

    total_swarm_tokens = 0
    for aid, content, tokens, latency in results:
        total_swarm_tokens += tokens
        snippet = content.replace("\n", " ")[:100]
        print(f"• Agent [{aid.upper()}]: {tokens} tokens | {latency:.1f}ms")
        print(f"  Snippet: {snippet}...\n")

    print(f"Total Swarm Tokens Consumed: {total_swarm_tokens:,}")
    print("==================================================")

    await factory.close()


if __name__ == "__main__":
    asyncio.run(run_swarm())
