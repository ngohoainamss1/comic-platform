import os
import re
import libsql_client
from dotenv import load_dotenv

load_dotenv(r"C:\Users\Loki\Desktop\sub-agent\project\comic-platform\.env")

TURSO_URL = os.getenv("TURSO_DATABASE_URL", "").replace("libsql://", "https://")
TURSO_TOKEN = os.getenv("TURSO_AUTH_TOKEN", "")

db = libsql_client.create_client_sync(url=TURSO_URL, auth_token=TURSO_TOKEN)

print("Đang quét các chương trong database...")
res = db.execute("SELECT id, chapter_number, title FROM chapters")
rows = res.rows
print(f"Tổng số chương: {len(rows)}")

fixed_count = 0
for row in rows:
    ch_id = int(row[0])
    ch_num = float(row[1])
    old_title = str(row[2] or "").strip()

    if not old_title:
        new_title = f"Chapter {ch_num:g}"
    else:
        # Clean view counts and timestamps
        t = old_title
        t = re.sub(r'\s+\d{1,3}(?:[.,]\d{3})+\b.*$', '', t)
        t = re.sub(r'\s+\d+\s+(?:tháng|ngày|giờ|phút|tuần|năm|giây|views?|lượt xem).*$', '', t, flags=re.IGNORECASE)
        t = re.sub(rf'(?:chap(?:ter)?|chương|phần|part|tap|ep|c)\s*{ch_num:g}\s+\d+$', f'Chapter {ch_num:g}', t, flags=re.IGNORECASE)
        t = re.sub(r'\s+\d+$', '', t).strip()
        new_title = t or f"Chapter {ch_num:g}"

    if new_title != old_title:
        db.execute("UPDATE chapters SET title = ? WHERE id = ?", [new_title, ch_id])
        print(f"  [Fix] ID {ch_id}: '{old_title}' -> '{new_title}'")
        fixed_count += 1

print(f"Đã sửa tên thành công cho {fixed_count} chương!")
db.close()
