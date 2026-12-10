#!/usr/bin/env python3
"""
Cognitive Mesh — Main Entry Point
===================================

CLI interface for the Cognitive Mesh multi-agent AI system.

Modes:
    Interactive REPL   :  ``python main.py``
    Single query       :  ``python main.py "What is photosynthesis?"``
    Health check       :  ``python main.py --health``
    Benchmark          :  ``python main.py --benchmark``

Environment:
    Uses EasyCLIProxyAPI at http://localhost:8317 with the OpenAI-compatible
    ``/v1/chat/completions`` endpoint.
"""

from __future__ import annotations

import argparse
import asyncio
import io
import json
import os
import signal
import sys
import time
from pathlib import Path
from typing import Any

# Fix Windows console encoding for Unicode characters
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")

import httpx
from rich.console import Console
from rich.live import Live
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Prompt
from rich.table import Table
from rich.text import Text

# ---------------------------------------------------------------------------
# Project imports
# ---------------------------------------------------------------------------

from config.settings import settings
from core.agent_factory import AgentFactory
from core.meta_brain import MetaBrain
from core.orchestrator import Orchestrator
from core.scheduler import Scheduler
from core.state_manager import StateManager
from observability.logging import setup_logging, get_logger
from observability.metrics import MetricsCollector

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

BASE_URL = settings.base_url
API_KEY = settings.api_key
MODEL_ID = settings.model_id
TIMEOUT_S = settings.request_timeout
HEALTH_TIMEOUT_S = settings.health_timeout

console = Console(force_terminal=True, highlight=False)
metrics = MetricsCollector()
logger = None  # initialised in main()


# ═══════════════════════════════════════════════════════════════════════════
# LLM interaction
# ═══════════════════════════════════════════════════════════════════════════


async def _complete(
    prompt: str,
    *,
    model: str = MODEL_ID,
    max_tokens: int = 1024,
    temperature: float = 0.4,
    system_prompt: str | None = None,
) -> dict[str, Any]:
    """Send a chat completion request to the proxy and return a parsed result.

    Args:
        prompt: User message content.
        model: Model ID to use.
        max_tokens: Maximum tokens in the response.
        temperature: Sampling temperature.
        system_prompt: Optional system message.

    Returns:
        Dict with keys ``content``, ``tokens``, ``latency``, ``model``,
        ``confidence``, ``sources``, ``reasoning``.
    """
    messages: list[dict[str, str]] = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
    }
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    }

    start = time.monotonic()
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=TIMEOUT_S) as client:
        resp = await client.post(
            "/chat/completions", headers=headers, json=payload
        )
        resp.raise_for_status()

    latency = time.monotonic() - start
    body = resp.json()

    # Parse response
    choice = body["choices"][0]
    content = choice["message"]["content"]
    usage = body.get("usage", {})
    total_tokens = usage.get("total_tokens", 0)

    # Record metrics
    metrics.record_request(
        "main", model, tokens=total_tokens, latency=latency, success=True
    )

    return {
        "content": content,
        "tokens": total_tokens,
        "latency": latency,
        "model": body.get("model", model),
        "confidence": _estimate_confidence(content),
        "sources": [],
        "reasoning": _extract_reasoning_summary(content),
    }


def _estimate_confidence(content: str) -> float:
    """Heuristic confidence estimation based on response characteristics.

    A proper implementation would use the model's log-probs or a secondary
    evaluation pass.  This placeholder returns higher confidence for longer,
    more structured answers.
    """
    length = len(content)
    if length < 20:
        return 0.3
    if length < 100:
        return 0.5
    if length < 500:
        return 0.7
    return 0.85


def _extract_reasoning_summary(content: str) -> str:
    """Extract the first sentence(s) as a reasoning summary."""
    sentences = content.replace("\n", " ").split(". ")
    summary = ". ".join(sentences[:2]).strip()
    if len(summary) > 200:
        summary = summary[:200] + "..."
    return summary


# ═══════════════════════════════════════════════════════════════════════════
# Health check
# ═══════════════════════════════════════════════════════════════════════════


async def check_health() -> dict[str, Any]:
    """Check proxy connectivity and model availability.

    Returns:
        Dict with ``proxy_ok``, ``models``, ``latency``, and ``error`` keys.
    """
    result: dict[str, Any] = {
        "proxy_ok": False,
        "models": [],
        "latency": 0.0,
        "error": None,
    }
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    }

    try:
        start = time.monotonic()
        async with httpx.AsyncClient(base_url=BASE_URL, timeout=HEALTH_TIMEOUT_S) as client:
            resp = await client.get("/models", headers=headers)
        result["latency"] = time.monotonic() - start

        if resp.status_code == 200:
            result["proxy_ok"] = True
            body = resp.json()
            if isinstance(body, dict) and "data" in body:
                result["models"] = [m.get("id", "?") for m in body["data"]]
            elif isinstance(body, list):
                result["models"] = [m.get("id", "?") if isinstance(m, dict) else str(m) for m in body]
        else:
            result["error"] = f"HTTP {resp.status_code}"
    except httpx.ConnectError:
        result["error"] = "Connection refused -- is the proxy running?"
    except httpx.TimeoutException:
        result["error"] = "Connection timed out"
    except Exception as exc:
        result["error"] = str(exc)

    return result


def _print_health(health: dict[str, Any]) -> None:
    """Pretty-print health check results."""
    table = Table(title="[bold cyan]System Health[/]", show_header=False, min_width=50)
    table.add_column("Item", style="cyan", min_width=20)
    table.add_column("Status", min_width=30)

    if health["proxy_ok"]:
        table.add_row("Proxy Connection", "[bold green][OK] Connected[/]")
        table.add_row("Proxy Latency", f"{health['latency']*1000:.0f} ms")
        model_count = len(health["models"])
        table.add_row("Available Models", f"[green]{model_count}[/]")
        for mid in health["models"][:10]:
            marker = "[bold yellow]*[/] " if mid == MODEL_ID else "  "
            table.add_row("", f"{marker}{mid}")
    else:
        table.add_row("Proxy Connection", "[bold red][FAIL] Not Connected[/]")
        table.add_row("Error", f"[red]{health['error']}[/]")

    console.print(table)


# ═══════════════════════════════════════════════════════════════════════════
# Result display
# ═══════════════════════════════════════════════════════════════════════════


def _print_result(result: dict[str, Any]) -> None:
    """Pretty-print a completion result with Rich panels."""
    # Main content
    content_panel = Panel(
        Markdown(result["content"]),
        title="[bold green]Response[/]",
        border_style="green",
        padding=(1, 2),
    )
    console.print(content_panel)

    # Metadata row
    meta_table = Table(show_header=False, box=None, padding=(0, 2))
    meta_table.add_column("Label", style="dim")
    meta_table.add_column("Value")

    conf = result["confidence"]
    conf_color = "green" if conf >= 0.7 else "yellow" if conf >= 0.4 else "red"
    meta_table.add_row("Confidence", f"[{conf_color}]{conf:.0%}[/]")
    meta_table.add_row("Model", f"[dim]{result['model']}[/]")
    meta_table.add_row("Tokens", str(result["tokens"]))
    meta_table.add_row("Latency", f"{result['latency']:.2f}s")

    if result["reasoning"]:
        meta_table.add_row("Reasoning", f"[dim italic]{result['reasoning']}[/]")
    if result["sources"]:
        meta_table.add_row("Sources", ", ".join(result["sources"]))

    console.print(meta_table)
    console.print()


# ═══════════════════════════════════════════════════════════════════════════
# Benchmark
# ═══════════════════════════════════════════════════════════════════════════


async def run_benchmark() -> None:
    """Run a quick benchmark: sequential + concurrent requests."""
    console.print(
        Panel("[bold cyan]Cognitive Mesh Benchmark[/]", border_style="cyan")
    )
    metrics.reset()

    prompts = [
        "What is 2+2?",
        "Name three planets in our solar system.",
        "Explain recursion in one sentence.",
        "What colour is the sky?",
        "Define 'entropy' briefly.",
    ]

    # -- Sequential -----------------------------------------------------------
    console.print("\n[bold]Sequential requests (5)...[/]")
    seq_start = time.monotonic()
    for i, prompt in enumerate(prompts):
        try:
            result = await _complete(prompt, max_tokens=64)
            console.print(f"  [green][OK][/] {i+1}. {prompt[:40]:40s} -> {result['latency']:.2f}s")
        except Exception as exc:
            console.print(f"  [red][FAIL][/] {i+1}. {prompt[:40]:40s} -> {exc}")
    seq_elapsed = time.monotonic() - seq_start
    console.print(f"  [cyan]Total sequential:[/] {seq_elapsed:.2f}s")

    # -- Concurrent -----------------------------------------------------------
    console.print("\n[bold]Concurrent requests (5)...[/]")
    con_start = time.monotonic()
    tasks = [_complete(p, max_tokens=64) for p in prompts]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    con_elapsed = time.monotonic() - con_start

    for i, r in enumerate(results):
        if isinstance(r, Exception):
            console.print(f"  [red][FAIL][/] {i+1}. {prompts[i][:40]:40s} -> {r}")
        else:
            console.print(f"  [green][OK][/] {i+1}. {prompts[i][:40]:40s} -> {r['latency']:.2f}s")

    console.print(f"  [cyan]Total concurrent:[/] {con_elapsed:.2f}s")

    speedup = seq_elapsed / con_elapsed if con_elapsed > 0 else 0
    console.print(f"  [bold magenta]Speedup:[/] {speedup:.2f}x\n")

    # -- Metrics summary ------------------------------------------------------
    metrics.print_summary(console)
    report_path = metrics.export_json("reports/benchmark.json")
    console.print(f"\n[dim]Report saved to {report_path}[/]")


# ═══════════════════════════════════════════════════════════════════════════
# System status banner
# ═══════════════════════════════════════════════════════════════════════════


async def _print_startup_status() -> None:
    """Print a system status summary at startup."""
    console.print()
    console.print(
        Panel(
            "[bold cyan]Cognitive Mesh Ultimate[/]\n"
            "[dim]Multi-Agent AI System -- v0.1.0[/]",
            border_style="cyan",
            padding=(1, 4),
        )
    )

    health = await check_health()
    _print_health(health)

    if not health["proxy_ok"]:
        console.print(
            f"[bold yellow][!] Proxy not reachable. Start EasyCLIProxyAPI at {BASE_URL} "
            "to enable LLM access.[/]\n"
        )


# ═══════════════════════════════════════════════════════════════════════════
# Interactive REPL
# ═══════════════════════════════════════════════════════════════════════════


async def interactive_repl() -> None:
    """Run the interactive read-eval-print loop."""
    await _print_startup_status()

    console.print("[bold green]Interactive Mode[/]  --  type your query or a command.\n")
    console.print("[dim]Commands:  /health  /metrics  /clear  /help  /quit[/]\n")

    system_prompt = (
        "You are Cognitive Mesh, an advanced multi-agent AI assistant. "
        "Provide clear, accurate, and well-structured answers. "
        "When uncertain, state your confidence level."
    )

    while True:
        try:
            query = Prompt.ask("[bold cyan]mesh[/]")
        except (EOFError, KeyboardInterrupt):
            console.print("\n[dim]Goodbye![/]")
            break

        query = query.strip()
        if not query:
            continue

        # -- Built-in commands ------------------------------------------------
        if query.startswith("/"):
            cmd = query.lower().split()[0]
            if cmd in ("/quit", "/exit", "/q"):
                console.print("[dim]Goodbye![/]")
                break
            elif cmd == "/health":
                health = await check_health()
                _print_health(health)
                continue
            elif cmd == "/metrics":
                metrics.print_summary(console)
                continue
            elif cmd == "/clear":
                console.clear()
                continue
            elif cmd == "/help":
                _print_help()
                continue
            else:
                console.print(f"[yellow]Unknown command: {cmd}[/]")
                continue

        # -- LLM query --------------------------------------------------------
        try:
            with console.status("[cyan]Thinking...[/]", spinner="line"):
                result = await _complete(
                    query, system_prompt=system_prompt, max_tokens=1024
                )
            _print_result(result)
        except httpx.ConnectError:
            console.print("[red][X] Cannot reach the proxy. Is it running?[/]\n")
        except httpx.HTTPStatusError as exc:
            console.print(f"[red][X] HTTP {exc.response.status_code}: {exc.response.text[:200]}[/]\n")
        except Exception as exc:
            console.print(f"[red][X] Error: {exc}[/]\n")
            if logger:
                logger.error("query_failed", error=str(exc), query=query[:100])


def _print_help() -> None:
    """Print REPL help text."""
    help_table = Table(title="[bold cyan]Commands[/]", show_header=True)
    help_table.add_column("Command", style="cyan")
    help_table.add_column("Description")
    help_table.add_row("/health", "Check proxy and model connectivity")
    help_table.add_row("/metrics", "Show collected metrics summary")
    help_table.add_row("/clear", "Clear the terminal")
    help_table.add_row("/help", "Show this help message")
    help_table.add_row("/quit", "Exit the REPL")
    console.print(help_table)
    console.print()


# ═══════════════════════════════════════════════════════════════════════════
# Single-query mode
# ═══════════════════════════════════════════════════════════════════════════


def _component_base_url() -> str:
    """Return the proxy root expected by core components.

    The direct CLI client uses an OpenAI ``/v1`` base URL, while core clients
    append ``/v1/...`` themselves.
    """
    return BASE_URL.removesuffix("/v1")


async def _run_mesh_query(query: str) -> dict[str, Any]:
    """Execute *query* through the actual Cognitive Mesh pipeline."""
    project_root = Path(__file__).resolve().parent
    orchestrator = Orchestrator(
        meta_brain=MetaBrain(
            api_base=_component_base_url(), api_key=API_KEY, model=MODEL_ID
        ),
        scheduler=Scheduler(max_concurrency=5),
        agent_factory=AgentFactory(
            api_base=_component_base_url(),
            api_key=API_KEY,
            model=MODEL_ID,
            agents_yaml_path=project_root / "config" / "agents.yaml",
        ),
        state_manager=StateManager(project_root / "data" / "cognitive_mesh.db"),
    )
    started = time.monotonic()
    try:
        await orchestrator.initialize()
        mesh_result = await orchestrator.process(query)
    finally:
        await orchestrator.shutdown()

    metrics.record_request(
        "orchestrator",
        MODEL_ID,
        tokens=mesh_result.total_tokens,
        latency=time.monotonic() - started,
        success=mesh_result.success,
    )
    if not mesh_result.success:
        raise RuntimeError(mesh_result.error or "Multi-agent execution failed")
    return {
        "content": mesh_result.output,
        "tokens": mesh_result.total_tokens,
        "latency": mesh_result.total_latency_ms / 1000,
        "model": MODEL_ID,
        "confidence": mesh_result.confidence,
        "sources": mesh_result.sources,
        "reasoning": (
            f"{mesh_result.reasoning_strategy}; "
            f"complexity={mesh_result.complexity}; "
            f"iterations={mesh_result.iterations}"
        ),
    }


async def single_query(query: str, *, direct: bool = False) -> None:
    """Process one query via the mesh, or use a direct call when requested."""
    system_prompt = (
        "You are Cognitive Mesh, an advanced multi-agent AI assistant. "
        "Provide clear, accurate, and well-structured answers."
    )
    try:
        with console.status("[cyan]Processing...[/]", spinner="line"):
            result = (
                await _complete(query, system_prompt=system_prompt)
                if direct
                else await _run_mesh_query(query)
            )
        _print_result(result)
    except httpx.ConnectError:
        console.print(f"[red][X] Cannot reach the proxy at {BASE_URL}. Is it running?[/]")
        sys.exit(1)
    except Exception as exc:
        console.print(f"[red][X] Error: {exc}[/]")
        sys.exit(1)


# ═══════════════════════════════════════════════════════════════════════════
# CLI argument parsing
# ═══════════════════════════════════════════════════════════════════════════


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        prog="cognitive-mesh",
        description="Cognitive Mesh Ultimate -- Multi-Agent AI System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python main.py                        # interactive REPL\n"
            '  python main.py "Explain quantum computing"  # single query\n'
            "  python main.py --health                # check connectivity\n"
            "  python main.py --benchmark             # run benchmark\n"
        ),
    )
    parser.add_argument(
        "query",
        nargs="?",
        default=None,
        help="Single query to process (omit for interactive mode)",
    )
    parser.add_argument(
        "--health",
        action="store_true",
        help="Run a health check against the proxy",
    )
    parser.add_argument(
        "--benchmark",
        action="store_true",
        help="Run a quick performance benchmark",
    )
    parser.add_argument(
        "--direct",
        action="store_true",
        help="Use one direct model call instead of the multi-agent pipeline",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Set logging verbosity (default: INFO)",
    )
    return parser.parse_args()


# ═══════════════════════════════════════════════════════════════════════════
# Entrypoint
# ═══════════════════════════════════════════════════════════════════════════


async def async_main() -> None:
    """Async entry point dispatching to the selected mode."""
    args = parse_args()

    # Logging
    setup_logging(level=args.log_level, log_to_file=True)
    global logger  # noqa: PLW0603
    logger = get_logger("main")
    logger.info("starting", mode="health" if args.health else "benchmark" if args.benchmark else "query" if args.query else "interactive")

    if args.health:
        health = await check_health()
        _print_health(health)
        sys.exit(0 if health["proxy_ok"] else 1)

    if args.benchmark:
        await run_benchmark()
        return

    if args.query:
        await single_query(args.query, direct=args.direct)
        return

    # Default: interactive REPL
    await interactive_repl()


def main() -> None:
    """Synchronous wrapper with graceful Ctrl+C handling."""
    try:
        asyncio.run(async_main())
    except KeyboardInterrupt:
        console.print("\n[dim]Interrupted. Goodbye![/]")
        sys.exit(0)


if __name__ == "__main__":
    main()
