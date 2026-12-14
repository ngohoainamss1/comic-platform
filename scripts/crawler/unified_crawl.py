# scripts/crawler/unified_crawl.py
import os
import sys
import time
import argparse

_PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from scripts.crawler.sync_manager import get_db, db_exec, get_adapter, scan_comic_url, run_sync

def run_unified_crawler():
    print("=== VinaReader Unified Single-Pass Crawler ===" )
    print("Strategy: Find oldest un-synced or pending comics, crawl all chapters & images, publish immediately, then proceed to next comic.")
    
    db_state = {"client": get_db()}
    try:
        # Run sync_manager in 'oldest-discovery' mode to queue up a batch of oldest comics
        print("[Phase 1] Discovery: Scanning catalog from oldest to newest...")
        run_sync(mode="oldest-discovery", max_comics=20, max_chapters=300)
        
        print("[Phase 2] Execution: Processing pending jobs comic by comic and publishing instantly...")
        run_sync(mode="process-jobs", max_comics=20, max_chapters=300)
        
        print("[Unified Crawler] Batch completed successfully.")
    finally:
        try:
            db_state["client"].close()
        except Exception:
            pass

if __name__ == "__main__":
    run_unified_crawler()
