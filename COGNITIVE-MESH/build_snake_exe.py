"""
Packager for Snake Game Executable (`build_snake_exe.py`).
Compiles snake_game.py into a standalone Windows .exe file using PyInstaller.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

root_dir = Path(__file__).resolve().parent

def build_snake() -> None:
    print("================================================================")
    print("   COGNITIVE-MESH — SNAKE GAME .EXE PACKAGER                    ")
    print("================================================================")

    subprocess.run(["taskkill", "/f", "/im", "SnakeGame.exe"], capture_output=True)

    script_path = root_dir / "snake_game.py"
    if not script_path.exists():
        print("❌ snake_game.py not found!")
        return

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--onefile",
        "--name",
        "SnakeGame",
        str(script_path),
    ]

    print(f"Executing packaging command: {' '.join(cmd)}")
    res = subprocess.run(cmd, capture_output=True, text=True)

    if res.returncode == 0:
        print("\n✨ Đóng gói SnakeGame.exe thành công!")
        print(f"📁 Tệp thực thi nằm tại: {root_dir / 'dist' / 'SnakeGame.exe'}")
    else:
        print("\n⚠️ Đóng gói PyInstaller gặp lỗi:")
        print(res.stderr)

if __name__ == "__main__":
    build_snake()
