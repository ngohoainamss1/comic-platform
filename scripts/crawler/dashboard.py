#!/usr/bin/env python3
"""
VinaReader Ultra-Parallel Local Crawler & Interactive CLI Dashboard
- Tối ưu hóa hiệu năng cực đại (Max Performance / Bug cmn xõa)
- Hỗ trợ 4+ Telegram Bot Workers tự động chia tải & tránh Rate Limit (429)
- Giao diện điều khiển tương tác trực tiếp trên CMD (Rich CLI / Menu)
"""
from __future__ import annotations

import os
import sys
import time
import subprocess
import threading
from dotenv import load_dotenv, set_key

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

load_dotenv(os.path.join(PROJECT_ROOT, ".env"))

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def get_current_settings():
    return {
        "CRAWLER_CHAPTER_WORKERS": os.getenv("CRAWLER_CHAPTER_WORKERS", "16"),
        "CRAWLER_IMAGE_WORKERS": os.getenv("CRAWLER_IMAGE_WORKERS", "24"),
        "CRAWLER_SCAN_WORKERS": os.getenv("CRAWLER_SCAN_WORKERS", "8"),
        "CRAWLER_DISCOVERY_PAGES": os.getenv("CRAWLER_DISCOVERY_PAGES", "5"),
        "CRAWLER_BATCH_LIMIT": os.getenv("CRAWLER_BATCH_LIMIT", "200"),
        "AVIF_QUALITY": os.getenv("AVIF_QUALITY", "75"),
        "AVIF_EFFORT": os.getenv("AVIF_EFFORT", "1"),
        "TG_BOT_TOKEN_1": os.getenv("TG_BOT_TOKEN_1", ""),
        "TG_BOT_TOKEN_2": os.getenv("TG_BOT_TOKEN_2", ""),
        "TG_BOT_TOKEN_3": os.getenv("TG_BOT_TOKEN_3", ""),
        "TG_BOT_TOKEN_4": os.getenv("TG_BOT_TOKEN_4", ""),
        "TG_STORAGE_CHANNEL_ID": os.getenv("TG_STORAGE_CHANNEL_ID", ""),
    }

def save_setting(key: str, value: str):
    env_path = os.path.join(PROJECT_ROOT, ".env")
    os.environ[key] = value
    set_key(env_path, key, value)

def run_crawler_process(extra_args: list[str] = None):
    cmd = [sys.executable, "-m", "scripts.crawler.sync_manager"]
    if extra_args:
        cmd.extend(extra_args)
    print(f"\n[🚀 Đang khởi chạy Crawler]: {' '.join(cmd)}\n")
    try:
        subprocess.run(cmd, cwd=PROJECT_ROOT)
    except KeyboardInterrupt:
        print("\n[⚠️] Đã dừng crawler bởi người dùng.")
    input("\nNhấn Enter để quay lại menu chính...")

def main_menu():
    while True:
        clear_screen()
        settings = get_current_settings()
        print("=" * 70)
        print(" 🚀 VINAREADER ULTRA-PARALLEL LOCAL CRAWLER & CLI DASHBOARD")
        print("=" * 70)
        print(" [ Cấu hình hiện tại ]: ")
        print(f"  1. Chapter Workers (Đa luồng chương): {settings['CRAWLER_CHAPTER_WORKERS']}")
        print(f"  2. Image Workers (Đa luồng ảnh/tải):    {settings['CRAWLER_IMAGE_WORKERS']}")
        print(f"  3. Scan Workers (Đa luồng quét nguồn): {settings['CRAWLER_SCAN_WORKERS']}")
        print(f"  4. Discovery Pages (Số trang quét):    {settings['CRAWLER_DISCOVERY_PAGES']}")
        print(f"  5. Batch Limit (Giới hạn batch):       {settings['CRAWLER_BATCH_LIMIT']}")
        print(f"  6. AVIF Quality (Chất lượng nén):      {settings['AVIF_QUALITY']}")
        print(f"  7. Telegram Bots 1-4 đã cấu hình:      {sum(1 for k in ['TG_BOT_TOKEN_1','TG_BOT_TOKEN_2','TG_BOT_TOKEN_3','TG_BOT_TOKEN_4'] if settings[k])}/4 bot")
        print(f"  8. Telegram Channel ID:                {settings['TG_STORAGE_CHANNEL_ID'] or '(Chưa thiết lập)'}")
        print("-" * 70)
        print(" [ Thao tác & Lệnh thực thi ]: ")
        print("  [1] Chạy Crawler Hết Công Suất (Max Speed / 4 Bots)")
        print("  [2] Chạy Chế Độ Quét & Cào Watchlist Liên Tục (24/7)")
        print("  [3] Kích Hoạt Nhanh Watchlist & Pending Jobs")
        print("  [4] Thiết lập / Cấu hình lại 4 Telegram Bot Tokens")
        print("  [5] Cấu hình tốc độ luồng & AVIF Quality")
        print("  [6] Kiểm tra trạng thái DB / Thống kê hàng đợi")
        print("  [0] Thoát")
        print("=" * 70)
        
        choice = input("👉 Nhập lựa chọn của bạn [0-6]: ").strip()
        
        if choice == '1':
            run_crawler_process()
        elif choice == '2':
            run_crawler_process(["--continuous"])
        elif choice == '3':
            run_crawler_process(["--process-pending"])
        elif choice == '4':
            clear_screen()
            print("=== CẤU HÌNH 4 TELEGRAM BOT TOKENS ===")
            for i in range(1, 5):
                key = f"TG_BOT_TOKEN_{i}"
                cur = settings.get(key, "")
                val = input(f"Nhập Token cho Bot {i} [hiện tại: {cur[:8]}...]: ").strip()
                if val:
                    save_setting(key, val)
            ch = input("Nhập Telegram Storage Channel ID (ví dụ -100...): ").strip()
            if ch:
                save_setting("TG_STORAGE_CHANNEL_ID", ch)
                save_setting("TG_CHANNEL_ID", ch)
            print("\n[✅] Đã lưu cấu hình Telegram bots thành công!")
            input("Nhấn Enter để tiếp tục...")
        elif choice == '5':
            clear_screen()
            print("=== CẤU HÌNH HIỆN NĂNG & TỐC ĐỘ ===")
            cw = input(f"Chapter Workers [{settings['CRAWLER_CHAPTER_WORKERS']}]: ").strip()
            if cw: save_setting("CRAWLER_CHAPTER_WORKERS", cw)
            iw = input(f"Image Workers [{settings['CRAWLER_IMAGE_WORKERS']}]: ").strip()
            if iw: save_setting("CRAWLER_IMAGE_WORKERS", iw)
            sw = input(f"Scan Workers [{settings['CRAWLER_SCAN_WORKERS']}]: ").strip()
            if sw: save_setting("CRAWLER_SCAN_WORKERS", sw)
            q = input(f"AVIF Quality (1-100) [{settings['AVIF_QUALITY']}]: ").strip()
            if q: save_setting("AVIF_QUALITY", q)
            print("\n[✅] Đã cập nhật cấu hình hiệu năng!")
            input("Nhấn Enter để tiếp tục...")
        elif choice == '6':
            clear_screen()
            print("=== THỐNG KÊ TRẠNG THÁI HỆ THỐNG ===")
            subprocess.run([sys.executable, "-c", "import sqlite3; conn = sqlite3.connect('comic.db'); print('Comics:', conn.execute('SELECT count(*) FROM comics').fetchone()[0]); print('Chapters:', conn.execute('SELECT count(*) FROM chapters').fetchone()[0]); print('Pages:', conn.execute('SELECT count(*) FROM chapter_pages').fetchone()[0]); print('Sync Jobs:', conn.execute('SELECT count(*) FROM sync_jobs').fetchone()[0]); print('Watchlists:', conn.execute('SELECT count(*) FROM comic_watchlists').fetchone()[0])"], cwd=PROJECT_ROOT)
            input("\nNhấn Enter để quay lại...")
        elif choice == '0':
            print("Tạm biệt!")
            break

if __name__ == '__main__':
    try:
        main_menu()
    except KeyboardInterrupt:
        print("\nThoát chương trình.")
