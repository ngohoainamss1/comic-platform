"""
Robust Python launcher for dual Antigravity CLI (agy) tabs with Vietnamese prompts.
Avoids Windows batch quoting and space-splitting issues.
"""

import subprocess
import sys
from pathlib import Path

def main():
    print("========================================================")
    print("Khoi chay 2 Tab Antigravity CLI (agy) - Mac dinh Tieng Viet")
    print("========================================================")

    # Prompt Tab 1 (Architect)
    prompt_tab1 = (
        "Bạn là Tab 1: Kiến trúc sư trưởng và Lập kế hoạch (Lead Architect & Planner) "
        "trong hệ thống hợp tác 2 tab Antigravity CLI. Đối tác của bạn là Tab 2 (Lập trình viên). "
        "Hãy thiết kế kiến trúc, chia nhỏ nhiệm vụ bằng tiếng Việt và phối hợp chặt chẽ."
    )

    # Prompt Tab 2 (Developer)
    prompt_tab2 = (
        "Bạn là Tab 2: Lập trình viên cao cấp và Thực thi mã nguồn (Senior Developer & Code Executor) "
        "trong hệ thống hợp tác 2 tab Antigravity CLI. Đối tác của bạn là Tab 1 (Kiến trúc sư). "
        "Hãy nhận thiết kế, viết code, chạy pytest bằng tiếng Việt và báo cáo tiến độ."
    )

    print("[Tab 1] Khoi chay Kiến trúc sư (agy --mode plan)...")
    subprocess.Popen([
        "cmd.exe", "/k",
        "agy", "--mode", "plan", "--prompt-interactive", prompt_tab1
    ])

    print("[Tab 2] Khoi chay Lập trình viên (agy --mode auto)...")
    subprocess.Popen([
        "cmd.exe", "/k",
        "agy", "--mode", "auto", "--prompt-interactive", prompt_tab2
    ])

    print("========================================================")
    print("Da mo 2 tab Antigravity CLI (agy) thanh cong!")
    print("========================================================")

if __name__ == "__main__":
    main()
