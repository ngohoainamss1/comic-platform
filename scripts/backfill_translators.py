import os
import re
import libsql_client
from dotenv import load_dotenv
from slugify import slugify

load_dotenv(r"C:\Users\Loki\Desktop\sub-agent\project\comic-platform\.env")

TURSO_URL = os.getenv("TURSO_DATABASE_URL", "").replace("libsql://", "https://")
TURSO_TOKEN = os.getenv("TURSO_AUTH_TOKEN", "")

def normalize_slug(text: str) -> str:
    return slugify(text or "")

db = libsql_client.create_client_sync(url=TURSO_URL, auth_token=TURSO_TOKEN)

print("Đang tạo bảng translators nếu chưa có...")
db.execute("""
    CREATE TABLE IF NOT EXISTS translators (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        slug TEXT NOT NULL UNIQUE,
        name TEXT NOT NULL
    )
""")

try:
    db.execute("ALTER TABLE comics ADD COLUMN translator_id INTEGER DEFAULT NULL")
except Exception:
    pass

print("Đang quét các truyện có trường translator...")
res = db.execute("SELECT id, translator FROM comics WHERE translator IS NOT NULL AND TRIM(translator) != ''")
rows = res.rows
print(f"Tìm thấy {len(rows)} truyện có thông tin dịch giả.")

updated_count = 0
for row in rows:
    comic_id = int(row[0])
    trans_name = str(row[1] or "").strip()
    if not trans_name or trans_name.lower() in {"đang cập nhật", "updating", "unknown", "n/a", "chưa rõ", "-"}:
        continue
    t_slug = normalize_slug(trans_name)
    if not t_slug:
        continue

    # Insert or ignore translator
    db.execute("INSERT OR IGNORE INTO translators (slug, name) VALUES (?, ?)", [t_slug, trans_name])
    t_row = db.execute("SELECT id FROM translators WHERE slug = ? LIMIT 1", [t_slug]).rows
    if t_row:
        t_id = int(t_row[0][0])
        db.execute("UPDATE comics SET translator_id = ? WHERE id = ?", [t_id, comic_id])
        updated_count += 1

print(f"Đã backfill thành công translator_id cho {updated_count} truyện!")
db.close()
