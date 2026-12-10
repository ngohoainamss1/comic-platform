"""
Independent Agent Tab Launcher (`run_agent_tab.py`).
Allows launching a dedicated Antigravity CLI / agent tab for a specific role (e.g. architect, coder)
that automatically connects to the AgentMessageBus to communicate with other agent tabs.
"""

from __future__ import annotations

import asyncio
import sys
import argparse
from pathlib import Path

from rich.console import Console
from rich.panel import Panel

root_dir = Path(__file__).resolve().parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from core.agent_bus import AgentMessageBus
from config.settings import settings
import httpx

console = Console()


async def run_agent_interactive_tab(agent_name: str, role: str) -> None:
    bus = AgentMessageBus()
    
    console.print(Panel(
        f"[bold cyan]🤖 ANTIGRAVITY AGENT TAB: {agent_name.upper()}[/bold cyan]\n"
        f"Role: {role}\n"
        f"Connected to Shared Agent Message Bus.\n"
        f"Type a message to broadcast/send to other agent tabs, or type 'check' to read inbox.",
        border_style="cyan"
    ))

    api_base = settings.base_url
    api_key = settings.api_key
    model = settings.model_id

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    async with httpx.AsyncClient(timeout=60.0) as client:
        while True:
            # Check inbox first
            messages = bus.get_messages(agent_name)
            for msg in messages:
                console.print(Panel(f"[bold yellow]📩 Message from [{msg['sender']}]:[/bold yellow]\n{msg['content']}", border_style="yellow"))

            try:
                # Prompt user input asynchronously or sync in loop
                user_input = await asyncio.get_event_loop().run_in_executor(
                    None, input, f"\n[{agent_name}] (> send [recipient] [msg] | > ask [msg] | quit): "
                )
                user_input = user_input.strip()

                if not user_input:
                    continue
                if user_input.lower() in ["quit", "exit"]:
                    console.print("[bold cyan]Exiting agent tab...[/bold cyan]")
                    break

                if user_input.startswith("send "):
                    parts = user_input.split(" ", 2)
                    if len(parts) >= 3:
                        recipient, content = parts[1], parts[2]
                        bus.send_message(agent_name, recipient, content)
                        console.print(f"[bold green]✔ Sent message to {recipient}[/bold green]")
                    else:
                        console.print("[red]Usage: send [recipient] [message][/red]")
                elif user_input.startswith("broadcast "):
                    content = user_input[10:].strip()
                    bus.send_message(agent_name, "all", content)
                    console.print(f"[bold green]✔ Broadcasted message to all agents[/bold green]")
                else:
                    # Treat as prompt to this agent via LLM, then broadcast summary to others!
                    payload = {
                        "model": model,
                        "messages": [
                            {"role": "system", "content": f"You are agent {agent_name} with role: {role}."},
                            {"role": "user", "content": user_input}
                        ]
                    }
                    with console.status(f"{agent_name} is thinking...", spinner="dots"):
                        resp = await client.post(f"{api_base}/chat/completions", headers=headers, json=payload)
                        resp.raise_for_status()
                        answer = resp.json()["choices"][0]["message"]["content"]
                    
                    console.print(Panel(answer, title=f"{agent_name} Output", border_style="green"))
                    
                    # Auto-broadcast result summary to others
                    bus.send_message(agent_name, "all", f"[{agent_name} Update]: {answer[:200]}...")

            except Exception as e:
                console.print(f"[bold red]❌ Error: {e}[/bold red]")


def main():
    parser = argparse.ArgumentParser(description="Run an independent agent tab")
    parser.add_argument("name", help="Name of this agent (e.g. architect, coder)")
    parser.add_argument("--role", default="Specialist Agent", help="Role description")
    args = parser.parse_args()

    asyncio.run(run_agent_interactive_tab(args.name, args.role))


if __name__ == "__main__":
    main()
