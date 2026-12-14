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

    print("=== VinaReader True Single-Pass Sequential Crawler ===")
    print("Strategy: Find oldest comic -> crawl all its chapters & images -> publish immediately -> move to next comic.")
    
    try:
        # We run discovery and immediate processing in a single integrated flow
        print(f"[Unified Pipeline] Starting oldest-first discovery and sequential immediate execution (max_comics={args.max_comics})...")
        
        # Step 1: Discover oldest comics into sync_jobs
        run_sync(mode="oldest-discovery", max_comics=args.max_comics, max_chapters=args.max_chapters)
        
        # Step 2: Process pending jobs comic by comic completely before next
        run_sync(mode="process-jobs", max_comics=args.max_comics, max_chapters=args.max_chapters)
        
        print("[Unified Crawler] Complete sequential batch finished successfully.")
    except Exception as e:
        print(f"[Unified Crawler Error] {e}")

if __name__ == "__main__":
    run_unified_crawler()
