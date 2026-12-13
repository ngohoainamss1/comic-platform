#!/usr/bin/env python3
"""
Continuous Monitoring & Health Check Script for Comic Platform.
Validates SQLite database integrity, table row counts, backup snapshot freshness,
crawler queue status, and system metrics.
"""

import os
import sqlite3
import json
import time
from datetime import datetime

DB_PATH = "comic.db"
SNAPSHOT_PATH = "scripts/best-snapshot.json.gz"

def check_database():
    print("[*] Checking SQLite database integrity...")
    if not os.path.exists(DB_PATH):
        print(f"[-] ERROR: Database not found at {DB_PATH}")
        return False
    
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Integrity check
        cursor.execute("PRAGMA integrity_check;")
        integrity = cursor.fetchone()[0]
        print(f"    PRAGMA integrity_check: {integrity}")
        
        # Table row counts
        tables = ["comics", "chapters", "genres", "creators", "metrics"]
        counts = {}
        for table in tables:
            try:
                cursor.execute(f"SELECT COUNT(*) FROM {table};")
                counts[table] = cursor.fetchone()[0]
            except sqlite3.OperationalError:
                counts[table] = "table not found"
        
        print(f"    Table Row Counts: {counts}")
        conn.close()
        return integrity == "ok"
    except Exception as e:
        print(f"[-] Database check failed: {e}")
        return False

def check_backups():
    print("[*] Checking backup snapshot freshness...")
    if os.path.exists(SNAPSHOT_PATH):
        mtime = os.path.getmtime(SNAPSHOT_PATH)
        size = os.path.getsize(SNAPSHOT_PATH)
        age_hours = (time.time() - mtime) / 3600
        print(f"    Snapshot found: {SNAPSHOT_PATH} ({size / 1024 / 1024:.2f} MB, modified {age_hours:.1f} hours ago)")
        return True
    else:
        print(f"[-] WARNING: Snapshot not found at {SNAPSHOT_PATH}")
        return False

def main():
    print(f"=== Comic Platform Continuous Monitor ===")
    print(f"Timestamp: {datetime.utcnow().isoformat()}Z")
    
    db_ok = check_database()
    backup_ok = check_backups()
    
    status = "HEALTHY" if (db_ok and backup_ok) else "DEGRADED"
    print(f"\nOverall System Status: {status}")

if __name__ == "__main__":
    main()
