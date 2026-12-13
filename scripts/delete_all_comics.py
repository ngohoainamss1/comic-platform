import os
import sys
import sqlite3

if "--confirm" not in sys.argv:
    print("Cảnh báo: Script này sẽ xóa toàn bộ dữ liệu truyện trong comic.db cục bộ.")
    print("Chạy với cờ --confirm để xác nhận thực thi.")
    sys.exit(0)

db_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "comic.db"))
conn = sqlite3.connect(db_path)
cur = conn.cursor()

print("Đang xóa toàn bộ dữ liệu truyện, chương, trang, bình luận và bookmark...")

statements = [
    "DELETE FROM chapter_pages",
    "DELETE FROM chapters",
    "DELETE FROM comic_genres",
    "DELETE FROM comic_watchlists",
    "DELETE FROM comments",
    "DELETE FROM comment_likes",
    "DELETE FROM user_bookmarks",
    "DELETE FROM user_history",
    "DELETE FROM comics",
    "DELETE FROM authors",
    "DELETE FROM translators"
]

for stmt in statements:
    try:
        cur.execute(stmt)
        print(f"  [OK] Thực thi: {stmt}")
    except Exception as e:
        print(f"  [Lỗi] {stmt}: {e}")

conn.commit()
print("Đã xóa sạch toàn bộ truyện và dữ liệu liên quan thành công!")
conn.close()
