import sqlite3
conn = sqlite3.connect('comic.db')
print(conn.execute("SELECT comic_slug, chapter_number, status, error_log FROM sync_jobs WHERE comic_slug='doll-no-yakata'").fetchall())
conn.close()
