"""
EasyCLIProxyAPI Direct Chat REPL (`openai_chat_repl.py`).
A lightweight, lightning-fast interactive chat client that connects directly to 
EasyCLIProxyAPI (http://127.0.0.1:8317/v1) using gemini-3.5-flash-lite.
Designed to run cleanly inside herdr terminal panes.
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path
import httpx
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.prompt import Prompt

console = Console()


async def run_openai_repl():
    api_base = "http://127.0.0.1:8317/v1"
    api_key = "123456"
    model = "gemini-3.5-flash-lite"

    console.print(Panel(
        f"[bold cyan]⚡ EASY CLI PROXY API — DIRECT CHAT CLIENT[/bold cyan]\n"
        f"Endpoint: [green]{api_base}[/green]\n"
        f"Model: [green]{model}[/green]\n"
        f"Type 'exit' or 'quit' to exit.",
        border_style="cyan"
    ))

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    chat_history = []

    async with httpx.AsyncClient(timeout=60.0) as client:
        while True:
            try:
                user_input = Prompt.ask("\n[bold green]👤 You[/bold green]")
                if not user_input.strip():
                    continue
                if user_input.strip().lower() in ["exit", "quit"]:
                    console.print("[bold cyan]👋 Goodbye![/bold cyan]")
                    break

                chat_history.append({"role": "user", "content": user_input})

                payload = {
                    "model": model,
                    "messages": chat_history,
                    "temperature": 0.3,
                }

                with console.status("[bold yellow]AI is thinking via EasyCLIProxyAPI...", spinner="dots"):
                    resp = await client.post(f"{api_base}/chat/completions", headers=headers, json=payload)
                    resp.raise_for_status()
                    data = resp.json()
                    answer = data["choices"][0]["message"]["content"]

                chat_history.append({"role": "assistant", "content": answer})
                console.print(Panel(Markdown(answer), title=f"EasyCLIProxyAPI ({model})", border_style="green"))

            except (KeyboardInterrupt, EOFError):
                console.print("\n[bold cyan]👋 Goodbye![/bold cyan]")
                break
            except Exception as e:
                console.print(f"[bold red]❌ Error: {e}[/bold red]")


def main():
    asyncio.run(run_openai_repl())


if __name__ == "__main__":
    main()
