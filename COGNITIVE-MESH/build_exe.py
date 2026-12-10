"""
Standalone .exe Packager using PyInstaller (`build_exe.py`).
Kills any running instances and compiles casio_calculator.py into a single-file Windows executable (.exe).
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

root_dir = Path(__file__).resolve().parent


def build_executable() -> None:
    print("================================================================")
    print("   COGNITIVE MESH — PYINSTALLER STANDALONE .EXE PACKAGER        ")
    print("================================================================")

    # Kill any running instances to release file locks
    subprocess.run(["taskkill", "/f", "/im", "CasioFX570.exe"], capture_output=True)

    script_path = root_dir / "casio_calculator.py"
    if not script_path.exists():
        print("❌ casio_calculator.py not found!")
        return

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconsole",
        "--onefile",
        "--name",
        "CasioFX570",
        str(script_path),
    ]

    print(f"Executing packaging command: {' '.join(cmd)}")
    res = subprocess.run(cmd, capture_output=True, text=True)

    if res.returncode == 0:
        print("\n✨ Đóng gói thành công tệp .exe!")
        print(f"📁 Tệp thực thi nằm tại: {root_dir / 'dist' / 'CasioFX570.exe'}")
    else:
        print("\n⚠️ Đóng gói PyInstaller gặp lỗi:")
        print(res.stderr)


if __name__ == "__main__":
    build_executable()
