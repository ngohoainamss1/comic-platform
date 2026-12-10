import os
import libsql_client
from dotenv import load_dotenv

load_dotenv(r"C:\Users\Loki\Desktop\sub-agent\project\comic-platform\.env")

TURSO_URL = os.getenv("TURSO_DATABASE_URL", "").replace("libsql://", "https://")
TURSO_TOKEN = os.getenv("TURSO_AUTH_TOKEN", "")

db = libsql_client.create_client_sync(url=TURSO_URL, auth_token=TURSO_TOKEN)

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
        db.execute(stmt)
        print(f"  [OK] Thực thi: {stmt}")
    except Exception as e:
        print(f"  [Lỗi] {stmt}: {e}")

print("Đã xóa sạch toàn bộ truyện và dữ liệu liên quan thành công!")
db.close()
