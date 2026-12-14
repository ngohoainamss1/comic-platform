# scripts/crawler/unified_crawl.py
import os
import sys

_PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from scripts.crawler.sync_manager import run_sync, get_db

def run_unified_crawler():
    print("=== VinaReader Unified Single-Pass Crawler ===")
    print("Strategy: Find oldest un-synced or pending comics, crawl all chapters & images, publish immediately, then proceed to next comic.")
    
    try:
        # Phase 1: Discovery (Oldest First) to populate sync_jobs
        print("[Phase 1] Discovery: Scanning catalog from oldest to newest...")
        run_sync(mode="oldest-discovery", max_comics=10, max_chapters=200)
        
        # Phase 2: Process jobs sequentially comic by comic and publish instantly
        print("[Phase 2] Execution: Processing pending jobs comic by comic and publishing instantly...")
        run_sync(mode="process-jobs", max_comics=10, max_chapters=200)
        
        print("[Unified Crawler] Batch completed successfully.")
    except Exception as e:
        print(f"[Unified Crawler Error] {e}")

if __name__ == "__main__":
    run_unified_crawler()
