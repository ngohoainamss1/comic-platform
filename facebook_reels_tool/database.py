import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "data", "reels_vault.db")

def get_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = get_db()
    cursor = conn.cursor()
    
    # Bảng Pages (Kênh Facebook)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS pages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        url TEXT UNIQUE NOT NULL,
        category TEXT DEFAULT 'Chung',
        avatar_url TEXT,
        followers TEXT DEFAULT 'N/A',
        tags TEXT DEFAULT '',
        created_at TEXT NOT NULL
    )
    """)
    
    # Bảng Reels (Video ngắn)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS reels (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        page_id INTEGER,
        reel_id TEXT UNIQUE NOT NULL,
        title TEXT,
        video_url TEXT,
        thumbnail_url TEXT,
        duration INTEGER DEFAULT 0,
        views INTEGER DEFAULT 0,
        published_at TEXT,
        local_path TEXT,
        is_downloaded INTEGER DEFAULT 0,
        FOREIGN KEY (page_id) REFERENCES pages (id) ON DELETE CASCADE
    )
    """)
    
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")
