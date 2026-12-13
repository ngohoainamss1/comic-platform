import httpx
from bs4 import BeautifulSoup
import subprocess
import time

base_url = "https://vinahentai.love"
headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

comic_urls = set()
for page in range(1, 10): # Quét 9 trang danh sách
    url = f"{base_url}/danh-sach?page={page}" if page > 1 else f"{base_url}/danh-sach"
    print(f"Đang quét danh sách: {url}")
    try:
        res = httpx.get(url, headers=headers, follow_redirects=True, timeout=20)
        if res.status_code != 200:
            print(f"Trang {page} trả về status {res.status_code}, dừng quét.")
            break
        soup = BeautifulSoup(res.text, "html.parser")
        links = soup.select("a[href*='/truyen-hentai/']")
        found_on_page = 0
        for a in links:
            href = a.get("href")
            if href:
                if href.startswith("/"):
                    href = base_url + href
                # Chỉ lấy link truyện gốc (không phải phân trang hay bình luận)
                if "/truyen-hentai/" in href:
                    comic_urls.add(href)
                    found_on_page += 1
        print(f"  -> Tìm thấy {found_on_page} link truyện trên trang {page}.")
        if found_on_page == 0:
            break
    except Exception as e:
        print(f"Lỗi quét trang {page}: {e}")
        break

print(f"\nTổng cộng thu thập được {len(comic_urls)} bộ truyện độc nhất từ https://vinahentai.love/")

# Thêm sync source cho vinahentai.love sử dụng SQLite cục bộ
import os
import sqlite3

db_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "comic.db"))
conn = sqlite3.connect(db_path)
cursor = conn.cursor()
cursor.execute("""
    INSERT OR IGNORE INTO sync_sources (name, base_url, feed_url, adapter_type, is_active)
    VALUES (?, ?, ?, 'standard', 1)
""", ["VinaHentai Love", "https://vinahentai.love", "https://vinahentai.love/danh-sach"])
conn.commit()
conn.close()

# Cào từng truyện
for i, comic_url in enumerate(sorted(comic_urls)):
    print(f"\n[{i+1}/{len(comic_urls)}] Đang cào truyện: {comic_url}")
    try:
        subprocess.run(["python", "-m", "scripts.crawler.sync_manager", "--comic-url", comic_url], check=True)
    except Exception as e:
        print(f"  [Lỗi cào truyện {comic_url}]: {e}")
    time.sleep(0.5)

print("\nHOÀN TẤT CÀO TOÀN BỘ TRUYỆN TỪ https://vinahentai.love/!")
