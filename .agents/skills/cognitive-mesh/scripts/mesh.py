"""
Cognitive Mesh Ultimate — Unified Master CLI (`mesh.py`)
======================================================
The single, unified entry point for all CLI-first operations:
- Interactive REPL Chat with context retention
- Single query execution
- Live multi-agent terminal dashboard
- System health check
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.prompt import Prompt
from rich.status import Status
from rich.table import Table

root_dir = Path(__file__).resolve().parents[4] / "COGNITIVE-MESH"
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from config.settings import settings
from core.meta_brain import MetaBrain, ComplexityLevel, ReasoningStrategy
from core.orchestrator import Orchestrator
from core.scheduler import Scheduler
from core.agent_factory import AgentFactory
from core.state_manager import StateManager

console = Console(force_terminal=True, highlight=False)


async def run_repl() -> None:
    console.print(Panel.fit(
        "[bold cyan]🧠 COGNITIVE MESH ULTIMATE — MASTER CLI REPL[/bold cyan]\n"
        "[dim]Hệ thống điều phối Multi-Agent (CLI-First Experience)[/dim]",
        border_style="cyan"
    ))

    brain = MetaBrain(api_base=settings.base_url, api_key=settings.api_key, model=settings.model_id)
    scheduler = Scheduler(max_concurrency=4)
    factory = AgentFactory(api_base=settings.base_url, api_key=settings.api_key, model=settings.model_id)
    state_mgr = StateManager(db_path=root_dir / "data" / "mesh_repl_state.db")

    orch = Orchestrator(brain, scheduler, factory, state_mgr)
    
    with Status("[bold green]Đang khởi tạo hệ thống Multi-Agent...", console=console):
        await orch.initialize()

    console.print("[green]✔ Khởi tạo thành công! Nhập 'exit' hoặc 'quit' để thoát.[/green]\n")
    chat_history: list[str] = []

    try:
        while True:
            try:
                user_input = Prompt.ask("\n[bold yellow]👤 Bạn[/bold yellow]")
            except (KeyboardInterrupt, EOFError):
                break

            if not user_input or user_input.strip().lower() in ("exit", "quit", "q"):
                console.print("[cyan]Tạm biệt! Hẹn gặp lại.[/cyan]")
                break

            chat_history.append(f"User: {user_input}")
            context_turns = "\n".join(chat_history[-6:])

            with Status("[bold cyan]🤖 Đội ngũ Multi-Agent đang suy luận & phối hợp...", console=console):
                try:
                    result = await orch.process(context_turns)
                    chat_history.append(f"Assistant: {result.output}")
                except Exception as e:
                    console.print(f"[bold red]❌ Lỗi thực thi: {e}[/bold red]")
                    continue

            console.print(Panel(
                Markdown(result.output),
                title=f"🤖 Cognitive Mesh [Complexity: {result.complexity} | Strategy: {result.reasoning_strategy} | Tokens: {result.total_tokens}]",
                border_style="blue"
            ))

    finally:
        await orch.shutdown()


async def run_single_query(query: str) -> None:
    brain = MetaBrain(api_base=settings.base_url, api_key=settings.api_key, model=settings.model_id)
    scheduler = Scheduler(max_concurrency=4)
    factory = AgentFactory(api_base=settings.base_url, api_key=settings.api_key, model=settings.model_id)
    state_mgr = StateManager(db_path=root_dir / "data" / "mesh_single_state.db")

    orch = Orchestrator(brain, scheduler, factory, state_mgr)
    await orch.initialize()
    try:
        with Status(f"[bold cyan]Đang xử lý câu hỏi: '{query}'...", console=console):
            result = await orch.process(query)

        console.print(Panel(
            Markdown(result.output),
            title=f"🤖 Cognitive Mesh Result [Task ID: {result.task_id} | Tokens: {result.total_tokens} | Latency: {result.total_latency_ms:.1f}ms]",
            border_style="green"
        ))
    finally:
        await orch.shutdown()


async def health_check() -> None:
    console.print("[bold cyan]🔍 Kiểm tra kết nối EasyCLIProxyAPI...[/bold cyan]")
    import httpx
    try:
        async with httpx.AsyncClient(base_url=settings.base_url, timeout=10.0) as client:
            resp = await client.get("/models", headers={"Authorization": f"Bearer {settings.api_key}"})
            if resp.status_code == 200:
                models = resp.json().get("data", [])
                console.print(f"[bold green]✔ Kết nối thành công! Tìm thấy {len(models)} models sẵn sàng.[/bold green]")
            else:
                console.print(f"[bold yellow]⚠ Phản hồi HTTP {resp.status_code}[/bold yellow]")
    except Exception as e:
        console.print(f"[bold red]❌ Không thể kết nối tới Proxy: {e}[/bold red]")


def main() -> None:
    parser = argparse.ArgumentParser(description="Cognitive Mesh Ultimate Unified Master CLI")
    parser.add_argument("query", nargs="?", help="Optional single query to process")
    parser.add_argument("--health", action="store_true", help="Run system health check")
    args = parser.parse_args()

    if args.health:
        asyncio.run(health_check())
    elif args.query:
        asyncio.run(run_single_query(args.query))
    else:
        asyncio.run(run_repl())


if __name__ == "__main__":
    main()
