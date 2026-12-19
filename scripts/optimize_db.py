import sqlite3
import os

db_path = "comic.db"
if os.path.exists(db_path):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("PRAGMA journal_mode=WAL;")
    cursor.execute("PRAGMA synchronous=NORMAL;")
    cursor.execute("PRAGMA cache_size=-64000;") # 64MB cache
    cursor.execute("PRAGMA mmap_size=3000000000;") # 3GB memory-mapped I/O
    cursor.execute("PRAGMA temp_store=MEMORY;")
    conn.commit()
    
    print("=== Advanced SQLite Performance Pragmas Applied ===")
    for row in cursor.execute("PRAGMA journal_mode;"):
        print(f"journal_mode: {row[0]}")
    for row in cursor.execute("PRAGMA synchronous;"):
        print(f"synchronous: {row[0]}")
    for row in cursor.execute("PRAGMA mmap_size;"):
        print(f"mmap_size: {row[0]}")
    conn.close()
else:
    print("comic.db not found.")
