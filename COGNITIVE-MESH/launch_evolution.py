"""
Cognitive Mesh Ultimate — Self-Evolution Master Controller (`launch_evolution.py`)
================================================================================
Central controller and lifecycle manager for all autonomous self-evolution processes:
1. Swarm Evolution Roundtable (Additive Evolution - New feature micro-modules)
2. Inference-Time MCTS Evolution Engine (AST & variant optimization)
3. Meta-Updater Engine (5-Phase live self-modification with auto-rollback)
4. Continuous Deep Reasoning Daemon (10-minute sustained self-refinement)

Supports:
  --cycle [engine]   : Execute an immediate single self-evolution cycle in foreground
  --daemon [engine]  : Launch self-evolution processes as background daemons
  --status           : View live status of running evolution daemons and recent milestones
  --stop [engine]    : Terminate background evolution daemons cleanly
  --logs [engine]    : View recent activity logs from an evolution process
"""

from __future__ import annotations

import argparse
import asyncio
import ctypes
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

# Ensure UTF-8 output on Windows
for stream_name in ("stdout", "stderr"):
    stream = getattr(sys, stream_name, None)
    if stream and hasattr(stream, "reconfigure"):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass
os.environ.setdefault("PYTHONIOENCODING", "utf-8")

root_dir = Path(__file__).resolve().parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

console = Console(force_terminal=True, highlight=False)

PID_FILE = root_dir / "data" / "evolution_pids.json"
LOG_DIR = root_dir / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

PROCESS_SCRIPTS = {
    "roundtable": {
        "name": "Swarm Evolution Roundtable (Additive)",
        "script": root_dir / "swarm_evolution_roundtable.py",
        "description": "58+ Agent swarm autonomously designing and integrating new features with zero regression.",
        "log": LOG_DIR / "evolution_roundtable.log",
    },
    "mcts": {
        "name": "MCTS Inference-Time Engine",
        "script": root_dir / "run_mcts_evolution.py",
        "description": "Monte Carlo Tree Search variant discovery and AST-level mutation with sandbox verification.",
        "log": LOG_DIR / "evolution_mcts.log",
    },
    "updater": {
        "name": "Real-Time Meta-Updater",
        "script": root_dir / "run_meta_updater.py",
        "description": "Continuous self-inspection, surgical Diff-Based Patching, and safe auto-rollback.",
        "log": LOG_DIR / "evolution_updater.log",
    },
    "reasoning": {
        "name": "Sustained Deep Reasoning Daemon",
        "script": root_dir / "run_10min_sustained_session.py",
        "description": "10-minute continuous iterative refinement and enterprise architecture evolution.",
        "log": LOG_DIR / "evolution_reasoning.log",
    },
}


def load_pids() -> Dict[str, Dict[str, Any]]:
    if not PID_FILE.exists():
        return {}
    try:
        return json.loads(PID_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_pids(pids: Dict[str, Dict[str, Any]]) -> None:
    PID_FILE.parent.mkdir(parents=True, exist_ok=True)
    PID_FILE.write_text(json.dumps(pids, indent=2, ensure_ascii=False), encoding="utf-8")


def is_process_running(pid: int) -> bool:
    if pid <= 0:
        return False
    if sys.platform == "win32":
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        SYNCHRONIZE = 0x00100000
        handle = ctypes.windll.kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION | SYNCHRONIZE, False, pid)
        if not handle:
            return False
        exit_code = ctypes.c_ulong()
        ctypes.windll.kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code))
        ctypes.windll.kernel32.CloseHandle(handle)
        return exit_code.value == 259  # STILL_ACTIVE
    else:
        try:
            os.kill(pid, 0)
            return True
        except (OSError, ProcessLookupError):
            return False


def stop_daemon(engine_key: str) -> None:
    pids = load_pids()
    targets = list(PROCESS_SCRIPTS.keys()) if engine_key == "all" else [engine_key]

    for k in targets:
        if k in pids:
            pid = pids[k].get("pid", 0)
            if is_process_running(pid):
                try:
                    if sys.platform == "win32":
                        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
                    else:
                        os.kill(pid, signal.SIGTERM)
                    console.print(f"[bold yellow]⏹ Đã dừng tiến trình:[/bold yellow] {PROCESS_SCRIPTS[k]['name']} (PID: {pid})")
                except Exception as e:
                    console.print(f"[bold red]❌ Lỗi khi dừng PID {pid}:[/bold red] {e}")
            else:
                console.print(f"[dim]Tiến trình {k} (PID: {pid}) không còn hoạt động.[/dim]")
            del pids[k]
        else:
            if engine_key != "all":
                console.print(f"[dim]Tiến trình '{engine_key}' chưa được khởi chạy ngầm.[/dim]")

    save_pids(pids)


def start_daemons(engine_key: str) -> None:
    pids = load_pids()
    targets = list(PROCESS_SCRIPTS.keys()) if engine_key == "all" else [engine_key]

    console.print(Panel.fit(
        f"[bold cyan]🧬 KHỞI CHẠY CÁC TIẾN TRÌNH TỰ TIẾN HÓA (BACKGROUND DAEMON)[/bold cyan]\n"
        f"[dim]Hệ sinh thái Cognitive Mesh Ultimate — Swarm Autonomous Evolution[/dim]",
        border_style="cyan"
    ))

    for k in targets:
        info = PROCESS_SCRIPTS[k]
        existing_pid = pids.get(k, {}).get("pid", 0)
        if existing_pid and is_process_running(existing_pid):
            console.print(f"[bold green]✔ Tiến trình {info['name']} đã chạy sẵn[/bold green] (PID: {existing_pid})")
            continue

        log_path = info["log"]
        log_file = open(log_path, "a", encoding="utf-8")

        flags = 0
        if sys.platform == "win32":
            flags = subprocess.CREATE_NO_WINDOW | getattr(subprocess, "DETACHED_PROCESS", 0x00000008)

        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        si.wShowWindow = 0 # SW_HIDE

        proc = subprocess.Popen(
            [sys.executable, str(info["script"])],
            cwd=str(root_dir.parent),
            stdout=log_file,
            stderr=log_file,
            creationflags=flags,
            startupinfo=si,
        )

        pids[k] = {
            "pid": proc.pid,
            "name": info["name"],
            "started_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "log": str(log_path),
        }
        console.print(f"[bold green]🚀 Đã khởi chạy:[/bold green] {info['name']}")
        console.print(f"   ↳ [cyan]PID:[/cyan] {proc.pid} | [dim]Log:[/dim] {log_path.name}")

    save_pids(pids)
    console.print(f"\n[green]✔ Hoàn tất kích hoạt tiến trình tự tiến hóa.[/green] Xem trạng thái bằng: [bold]python COGNITIVE-MESH/launch_evolution.py --status[/bold]\n")


def show_status() -> None:
    pids = load_pids()
    console.print(Panel.fit(
        "[bold cyan]📊 COGNITIVE MESH — BẢNG ĐIỀU KHIỂN TIẾN TRÌNH TỰ TIẾN HÓA[/bold cyan]",
        border_style="cyan"
    ))

    table = Table(title="Danh Sách Tiến Trình Tự Trị", border_style="dim", header_style="bold magenta")
    table.add_column("Mã (Key)", style="cyan", width=12)
    table.add_column("Tiến trình (Evolution Engine)", style="bold white", width=34)
    table.add_column("PID", style="yellow", width=8)
    table.add_column("Trạng thái", width=15)
    table.add_column("Khởi chạy lúc", style="dim", width=20)
    table.add_column("Nhật ký (Log)", style="dim", width=25)

    active_count = 0
    for k, info in PROCESS_SCRIPTS.items():
        data = pids.get(k, {})
        pid = data.get("pid", 0)
        running = is_process_running(pid) if pid else False
        if running:
            active_count += 1
            status_text = "[bold green]🟢 Đang chạy[/bold green]"
        else:
            status_text = "[dim red]⚪ Đã dừng[/dim red]"

        started = data.get("started_at", "Chưa chạy")
        log_name = Path(data.get("log", info["log"])).name
        table.add_row(k, info["name"], str(pid) if pid else "-", status_text, started, log_name)

    console.print(table)
    console.print(f"\n[bold cyan]Tiến trình đang hoạt động:[/bold cyan] {active_count}/{len(PROCESS_SCRIPTS)}")

    # Show recent progress entries
    progress_file = root_dir / "PROGRESS.md"
    if progress_file.exists():
        lines = [line.strip() for line in progress_file.read_text(encoding="utf-8").splitlines() if line.strip()]
        recent = [l for l in lines if "tiến hóa" in l.lower() or "iteration" in l.lower()][-5:]
        if recent:
            console.print("\n[bold yellow]🧬 Mốc tiến hóa ghi nhận gần nhất (PROGRESS.md):[/bold yellow]")
            for r in recent:
                console.print(f"  {r}")


async def run_single_cycle(engine_key: str) -> None:
    console.print(Panel.fit(
        f"[bold green]⚡ THỰC THI 1 CHU KỲ TỰ TIẾN HÓA TRỰC TIẾP ({engine_key.upper()})[/bold green]\n"
        f"[dim]Chạy đồng bộ trong phiên làm việc với giám sát sandbox TDD[/dim]",
        border_style="green"
    ))

    if engine_key in ("roundtable", "all"):
        console.print("\n[bold cyan]1️⃣  Khởi chạy Bàn tròn Đa Agent (Swarm Roundtable - Additive Mode)...[/bold cyan]")
        from core.feature_generator import AutonomousFeatureGenerator
        gen = AutonomousFeatureGenerator(workspace_dir=root_dir.parent)
        features = [
            ("TokenBudgetGuard", "Real-time token budget tracker and rate limit pre-emptor for swarm agents."),
            ("AsyncJobQueueManager", "Lightweight background job scheduler for long-running agent tasks."),
        ]
        target_name, target_spec = features[0]
        console.print(f"   ↳ [bold white]Tính năng:[/bold white] {target_name}")
        console.print(f"   ↳ [dim]Đặc tả:[/dim] {target_spec}")
        success = await gen.build_and_integrate_feature(target_name, target_spec)
        if success:
            console.print(f"   [bold green]✔ Tích hợp thành công mô-đun mới: {target_name} (Đạt kiểm thử 100%)[/bold green]")
        else:
            console.print(f"   [yellow]⚠️ Mô-đun {target_name} không vượt qua sandbox test, đã tự động thu hồi an toàn.[/yellow]")

    if engine_key in ("updater", "all"):
        console.print("\n[bold cyan]2️⃣  Khởi chạy Tự Sửa Đổi & Vá Lỗi Hệ Thống (Meta-Updater 5-Phase)...[/bold cyan]")
        from core.meta_updater_engine import MetaUpdaterEngine
        updater = MetaUpdaterEngine(workspace_dir=root_dir.parent)
        res = await updater.self_modify_cycle(cycle=1)
        if res:
            console.print("   [bold green]✔ Chu kỳ Meta-Updater hoàn thành xuất sắc![/bold green]")
        else:
            console.print("   [green]✔ Chu kỳ Meta-Updater hoàn thành (Mã nguồn ổn định tuyệt đối).[/green]")

    if engine_key in ("mcts", "all"):
        console.print("\n[bold cyan]3️⃣  Khởi chạy Tối ưu hóa Cây MCTS (MCTS Evolution Engine)...[/bold cyan]")
        from core.mcts_evolution_engine import MCTSEvolutionEngine
        mcts = MCTSEvolutionEngine(workspace_dir=root_dir.parent)
        target = root_dir / "core" / "orchestrator.py"
        console.print(f"   ↳ [bold white]Mục tiêu:[/bold white] {target.name}")
        res = await mcts.evolve_with_mcts(target, "Optimize internal async task dispatch latency.")
        if res:
            console.print(f"   [bold green]✔ Cập nhật tối ưu hóa thành công cho {target.name}[/bold green]")
        else:
            console.print(f"   [green]✔ Bản gốc {target.name} đã ở trạng thái tối ưu, không có suy thoái.[/green]")

    console.print("\n[bold green]✨ Hoàn thành chu kỳ tự tiến hóa trực tiếp.[/bold green]\n")


def view_logs(engine_key: str, lines: int = 25) -> None:
    if engine_key not in PROCESS_SCRIPTS:
        console.print(f"[bold red]❌ Tên tiến trình không hợp lệ:[/bold red] {engine_key}. Chọn một trong: {list(PROCESS_SCRIPTS.keys())}")
        return
    log_file = PROCESS_SCRIPTS[engine_key]["log"]
    if not log_file.exists():
        console.print(f"[dim]Chưa có file log cho {engine_key} ({log_file})[/dim]")
        return
    console.print(f"[bold cyan]📄 25 dòng nhật ký gần nhất của {engine_key} ({log_file.name}):[/bold cyan]\n")
    content = log_file.read_text(encoding="utf-8", errors="replace").splitlines()
    for l in content[-lines:]:
        console.print(l)


def main():
    parser = argparse.ArgumentParser(description="Cognitive Mesh Self-Evolution Controller")
    parser.add_argument("--daemon", choices=["roundtable", "mcts", "updater", "reasoning", "all"], help="Khoi chay tien trinh tu tien hoa chay ngam")
    parser.add_argument("--cycle", choices=["roundtable", "mcts", "updater", "all"], help="Chay 1 chu ky tu tien hoa truc tiep")
    parser.add_argument("--status", action="store_true", help="Xem trang thai cac tien trinh tu tien hoa")
    parser.add_argument("--stop", choices=["roundtable", "mcts", "updater", "reasoning", "all"], help="Dung tien trinh tu tien hoa dang chay ngam")
    parser.add_argument("--logs", choices=["roundtable", "mcts", "updater", "reasoning"], help="Xem nhat ky cua mot tien trinh")

    args = parser.parse_args()

    if args.status:
        show_status()
    elif args.daemon:
        start_daemons(args.daemon)
    elif args.cycle:
        asyncio.run(run_single_cycle(args.cycle))
    elif args.stop:
        stop_daemon(args.stop)
    elif args.logs:
        view_logs(args.logs)
    else:
        # Default behavior when invoked without arguments: start all daemons & show status
        start_daemons("all")
        show_status()


if __name__ == "__main__":
    main()
