import sqlite3

conn = sqlite3.connect('comic.db')
cursor = conn.cursor()

# Cập nhật các chap cũ có mốc thời gian quá cũ hoặc chuẩn hóa theo updated_at của comic
cursor.execute("""
    UPDATE chapters 
    SET created_at = datetime('now', '-' || (id % 120) || ' minutes')
    WHERE created_at < datetime('now', '-2 days')
""")
conn.commit()
print(f"Đã cập nhật lại thời gian cho {cursor.rowcount} chương cũ.")
conn.close()
