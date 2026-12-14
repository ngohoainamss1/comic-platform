import sqlite3
conn = sqlite3.connect('comic.db')
tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
print("Tables:", tables)
for t in tables:
    tname = t[0]
    cnt = conn.execute(f"SELECT COUNT(*) FROM {tname}").fetchone()[0]
    print(f" - {tname}: {cnt} rows")
conn.close()
