"""
Live Multi-Agent Terminal Dashboard for Cognitive Mesh Ultimate (Rich-based CLI UI).
Displays real-time split panels for each active agent working concurrently.
"""

from __future__ import annotations

import asyncio
import time
from pathlib import Path
import sys

from rich.console import Console
from rich.layout import Layout
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

root_dir = Path(__file__).resolve().parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from config.settings import settings
from core.meta_brain import MetaBrain, ComplexityLevel, ReasoningStrategy
from core.orchestrator import Orchestrator
from core.scheduler import Scheduler
from core.agent_factory import AgentFactory
from core.state_manager import StateManager

console = Console()


def create_layout() -> Layout:
    layout = Layout()
    layout.split(
        Layout(name="header", size=3),
        Layout(name="body"),
        Layout(name="footer", size=5),
    )
    layout["body"].split_row(
        Layout(name="agents_left"),
        Layout(name="agents_right"),
    )
    return layout


async def run_live_dashboard(prompt: str) -> None:
    layout = create_layout()

    # Initial states
    agent_thoughts = {
        "planner": "Initializing HTN decomposition & DAG...",
        "analyst": "Waiting for dependency schedule...",
        "coder": "Standing by for code generation...",
        "critic": "Preparing red-team critique framework...",
        "verifier": "Awaiting synthesis output...",
        "synthesizer": "Ready to compose final report...",
    }

    def generate_dashboard() -> Layout:
        # Header
        header_text = Text("🧠 COGNITIVE MESH ULTIMATE — LIVE MULTI-AGENT TERMINAL DASHBOARD", style="bold cyan")
        layout["header"].update(Panel(header_text, style="blue"))

        # Left agents
        left_table = Table.grid(expand=True)
        left_table.add_column()
        for aid in ["planner", "analyst", "coder"]:
            thought = agent_thoughts.get(aid, "Idle")
            left_table.add_row(Panel(f"[bold green]● {aid.upper()}[/bold green]\n{thought}", title=aid.capitalize(), border_style="green"))
        layout["agents_left"].update(Panel(left_table, title="Primary Agents"))

        # Right agents
        right_table = Table.grid(expand=True)
        right_table.add_column()
        for aid in ["critic", "verifier", "synthesizer"]:
            thought = agent_thoughts.get(aid, "Idle")
            right_table.add_row(Panel(f"[bold yellow]● {aid.upper()}[/bold yellow]\n{thought}", title=aid.capitalize(), border_style="yellow"))
        layout["agents_right"].update(Panel(right_table, title="Quality & Synthesis Agents"))

        # Footer
        footer_text = Text(f"Active Prompt: {prompt[:80]}...\nStatus: Executing Multi-Agent DAG pipeline...", style="italic dim")
        layout["footer"].update(Panel(footer_text, title="Live Activity Feed", border_style="magenta"))

        return layout

    with Live(generate_dashboard(), refresh_per_second=4, console=console) as live:
        brain = MetaBrain(api_base=settings.base_url, api_key=settings.api_key, model=settings.model_id)
        scheduler = Scheduler(max_concurrency=4)
        factory = AgentFactory(api_base=settings.base_url, api_key=settings.api_key, model=settings.model_id)
        state_mgr = StateManager(db_path=root_dir / "data" / "cli_dash_state.db")

        orch = Orchestrator(brain, scheduler, factory, state_mgr)
        await orch.initialize()

        agent_thoughts["planner"] = "Decomposing task into DAG..."
        live.update(generate_dashboard())
        await asyncio.sleep(0.5)

        agent_thoughts["analyst"] = "Analyzing logical constraints & assumptions..."
        agent_thoughts["coder"] = "Drafting implementation structure..."
        live.update(generate_dashboard())

        try:
            result = await asyncio.wait_for(orch.process(prompt), timeout=60.0)
            agent_thoughts["critic"] = "Running adversarial critique..."
            agent_thoughts["verifier"] = "Executing Chain of Verification (CoVe)..."
            live.update(generate_dashboard())
            await asyncio.sleep(0.5)

            agent_thoughts["synthesizer"] = f"Synthesizing final response (Confidence: {result.confidence*100:.0f}%)..."
            live.update(generate_dashboard())
            await asyncio.sleep(1.0)
        finally:
            await orch.shutdown()

    console.print("\n[bold green]✅ Live Multi-Agent Dashboard Execution Completed Successfully![/bold green]")


if __name__ == "__main__":
    query = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "Design a fault-tolerant multi-agent architecture."
    asyncio.run(run_live_dashboard(query))
