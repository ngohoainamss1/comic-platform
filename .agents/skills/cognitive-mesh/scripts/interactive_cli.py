"""
Interactive Terminal REPL for Cognitive Mesh Ultimate (CLI-First Experience).
Provides a gorgeous Rich-based interactive shell inside the terminal with Continuous Time-Bounded Loop integration.
"""

from __future__ import annotations

import asyncio
import sys
import re
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.prompt import Prompt
from rich.status import Status

root_dir = Path(__file__).resolve().parents[4] / "COGNITIVE-MESH"
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from config.settings import settings
from core.meta_brain import MetaBrain, ComplexityLevel, ReasoningStrategy
from core.orchestrator import Orchestrator
from core.scheduler import Scheduler
from core.agent_factory import AgentFactory
from core.state_manager import StateManager
from core.continuous_loop_engine import ContinuousLoopEngine

console = Console(force_terminal=True, highlight=False)


async def main_repl() -> None:
    console.print(Panel.fit(
        "[bold cyan]🧠 COGNITIVE MESH ULTIMATE — CLI MASTER REPL[/bold cyan]\n"
        "[dim]Hệ thống điều phối Multi-Agent trực tiếp trên Terminal (Tích hợp Continuous Loop Engine)[/dim]",
        border_style="cyan"
    ))

    brain = MetaBrain(api_base=settings.base_url, api_key=settings.api_key, model=settings.model_id)
    scheduler = Scheduler(max_concurrency=4)
    factory = AgentFactory(api_base=settings.base_url, api_key=settings.api_key, model=settings.model_id)
    state_mgr = StateManager(db_path=root_dir / "data" / "cli_repl_state.db")

    orch = Orchestrator(brain, scheduler, factory, state_mgr)
    
    with Status("[bold green]Đang khởi tạo hệ thống Multi-Agent...", console=console):
        await orch.initialize()

    console.print("[green]✔ Khởi tạo thành công! Nhập 'exit' hoặc 'quit' để thoát.[/green]")
    console.print("[yellow]💡 Gợi ý: Bạn có thể chat 'liên tục trong 5 phút để xây dựng...' để kích hoạt Động cơ Vòng lặp Tự động.[/yellow]\n")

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

            # Check if user requested continuous loop e.g. "liên tục trong X phút"
            match = re.search(r"liên tục trong\s+(\d+)\s+phút", user_input, re.IGNORECASE)
            if match:
                minutes = int(match.group(1))
                # Extract task description after the match or use the full input as task
                task_desc = user_input[match.end():].strip()
                if not task_desc:
                    task_desc = user_input

                console.print(f"[bold green]⚡ Phát hiện lệnh chạy liên tục trong {minutes} phút. Đang khởi động ContinuousLoopEngine...[/bold green]")
                engine = ContinuousLoopEngine(duration_minutes=minutes, initial_task=task_desc)
                
                # Temporarily pause orchestrator session or run engine
                try:
                    await engine.run()
                    console.print("[bold green]✔ Phiên chạy liên tục đã hoàn thành thành công và lưu Ledger![/bold green]")
                except Exception as e:
                    console.print(f"[bold red]❌ Lỗi trong Continuous Loop: {e}[/bold red]")
                continue

            chat_history.append(f"User: {user_input}")
            context_turns = "\n".join(chat_history[-6:])

            with Status("[bold cyan]🤖 Đội ngũ Multi-Agent đang suy luận & phối hợp...", console=console) as status:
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


if __name__ == "__main__":
    asyncio.run(main_repl())
