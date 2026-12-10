"""
Packager for Super Mario Pro Executable (`build_mario_exe.py`).
Compiles super_mario_pro.py into a standalone Windows .exe file using PyInstaller.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

root_dir = Path(__file__).resolve().parent

def build_mario() -> None:
    print("================================================================")
    print("   COGNITIVE MESH — SUPER MARIO PRO .EXE PACKAGER               ")
    print("================================================================")

    subprocess.run(["taskkill", "/f", "/im", "SuperMarioPro.exe"], capture_output=True)

    script_path = root_dir / "super_mario_pro.py"
    if not script_path.exists():
        print("❌ super_mario_pro.py not found!")
        return

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--onefile",
        "--name",
        "SuperMarioPro",
        str(script_path),
    ]

    print(f"Executing packaging command: {' '.join(cmd)}")
    res = subprocess.run(cmd, capture_output=True, text=True)

    if res.returncode == 0:
        print("\n✨ Đóng gói SuperMarioPro.exe thành công!")
        print(f"📁 Tệp thực thi nằm tại: {root_dir / 'dist' / 'SuperMarioPro.exe'}")
    else:
        print("\n⚠️ Đóng gói PyInstaller gặp lỗi:")
        print(res.stderr)

if __name__ == "__main__":
    build_mario()
