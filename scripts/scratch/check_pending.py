import sqlite3
conn = sqlite3.connect('comic.db')
rows = conn.execute("SELECT comic_slug, COUNT(*) FROM sync_jobs WHERE status='pending' GROUP BY comic_slug").fetchall()
print("Pending by comic:", rows)
conn.close()
