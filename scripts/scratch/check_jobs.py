import sqlite3
conn = sqlite3.connect('comic.db')
print("Total jobs:", conn.execute("SELECT COUNT(*) FROM sync_jobs").fetchone()[0])
print("Pending jobs:", conn.execute("SELECT COUNT(*) FROM sync_jobs WHERE status='pending'").fetchone()[0])
conn.close()
