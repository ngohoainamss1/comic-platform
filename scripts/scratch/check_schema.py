import sqlite3
conn = sqlite3.connect('comic.db')
print("Tables:", [row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()])
for t in ['sync_jobs', 'comics', 'chapters']:
    try:
        cols = [col[1] for col in conn.execute(f"PRAGMA table_info({t})").fetchall()]
        print(f"Table {t} columns:", cols)
    except Exception as e:
        print(f"Table {t} error:", e)
conn.close()
