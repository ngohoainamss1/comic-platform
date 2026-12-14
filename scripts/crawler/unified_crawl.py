# scripts/crawler/unified_crawl.py
import os
import sys
import argparse

_PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from scripts.crawler.sync_manager import run_sync, get_db

def run_unified_crawler():
    parser = argparse.ArgumentParser(description="VinaReader Unified Single-Pass Crawler")
    parser.add_argument("--max-comics", type=int, default=int(os.getenv("CRAWLER_MAX_COMICS", "200")), help="Số lượng truyện tối đa trong phiên")
    parser.add_argument("--max-chapters", type=int, default=int(os.getenv("CRAWLER_BATCH_LIMIT", "300")), help="Số chương tối đa mỗi truyện")
    args = parser.parse_args()

    print("=== VinaReader Unified Single-Pass Crawler ===")
    print(f"Strategy: Find oldest un-synced or pending comics (max {args.max_comics}), crawl all chapters & images (max {args.max_chapters} chaps), publish immediately.")
    
    try:
        # Phase 1: Discovery (Oldest First) to populate sync_jobs
        print(f"[Phase 1] Discovery: Scanning catalog (max_comics={args.max_comics})...")
        run_sync(mode="oldest-discovery", max_comics=args.max_comics, max_chapters=args.max_chapters)
        
        # Phase 2: Process jobs sequentially comic by comic and publish instantly
        print(f"[Phase 2] Execution: Processing pending jobs (max_comics={args.max_comics})...")
        run_sync(mode="process-jobs", max_comics=args.max_comics, max_chapters=args.max_chapters)
        
        print("[Unified Crawler] Batch completed successfully.")
    except Exception as e:
        print(f"[Unified Crawler Error] {e}")

if __name__ == "__main__":
    run_unified_crawler()
