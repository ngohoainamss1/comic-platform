# scripts/crawler/sync_manager.py
# VinaReader Smart Watchlist & Auto-Sync Crawler v3 (Asyncio + curl_cffi AsyncSession + pyvips ThreadPool)
import os
import sys
import asyncio
import time
import random
import json
import re
import shutil
import tempfile
import threading
import zlib
import sqlite3
import logging
from urllib.parse import urlparse, quote, urlsplit, urlunsplit
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import ThreadPoolExecutor

import logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("AsyncCrawler")

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, PROJECT_ROOT)

from dotenv import load_dotenv
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))

DB_PATH = os.path.abspath(os.getenv("TURSO_DATABASE_URL", "file:comic.db").replace("file:", ""))
TEMP_DIR = os.path.join(tempfile.gettempdir(), "comic_ingest_work_async")

CHAPTER_WORKERS = int(os.getenv("CRAWLER_CHAPTER_WORKERS", "32"))
IMAGE_WORKERS = int(os.getenv("CRAWLER_IMAGE_WORKERS", "128"))
SCAN_WORKERS = int(os.getenv("CRAWLER_SCAN_WORKERS", "32"))
DISCOVERY_PAGES = int(os.getenv("CRAWLER_DISCOVERY_PAGES", "30"))
BATCH_LIMIT = int(os.getenv("CRAWLER_BATCH_LIMIT", "1000"))
MAX_COMICS_LIMIT = int(os.getenv("CRAWLER_MAX_COMICS", "5000"))
SKIP_CHAPTER_THRESHOLD = int(os.getenv("CRAWLER_SKIP_CHAPTER_COUNT", "10"))
GH_IMAGE_BACKUP = os.getenv("CRAWLER_GH_IMAGE_BACKUP", "0").strip() != "0"
GH_BACKUP_REPO = os.getenv("GH_BACKUP_REPO", "")
GH_TOKEN = os.getenv("GH_TOKEN", "")
TG_CHANNEL_ID = os.getenv("TG_CHANNEL_ID", "-1004329811139")
CRAWLER_COOKIE = os.getenv("CRAWLER_COOKIE", "").strip()
CRAWLER_PROXY = os.getenv("CRAWLER_PROXY", "").strip()

from curl_cffi.requests import AsyncSession
from scripts.pipeline.slicer import pack_and_compress_chapter_images
from scripts.pipeline.uploader import parse_bot_tokens, upload_batch_to_telegram
from scripts.crawler.adapters.standard import StandardHtmlRssAdapter, ComicDetail

def normalize_vn_slug(title: str) -> str:
    from django.utils.text import slugify # fallback or simple regex
    import unicodedata
    s = unicodedata.normalize('NFKD', title).encode('ascii', 'ignore').decode('utf-8')
    s = re.sub(r'[^a-zA-Z0-9\s-]', '', s).lower()
    return re.sub(r'[-\s]+', '-', s).strip('-')

class AsyncComicCrawler:
    def __init__(self):
        self.db_lock = threading.Lock()
        self.tokens = parse_bot_tokens()
        if not self.tokens:
            raise RuntimeError("Không tìm thấy Telegram Bot Token nào trong .env!")

    def get_db(self):
        conn = sqlite3.connect(DB_PATH, timeout=30.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        conn.execute("PRAGMA mmap_size=2147483648;")
        return conn

    async def download_image_async(self, session: AsyncSession, url: str, dest_path: str, referer: str = "") -> bool:
        os.makedirs(os.path.dirname(dest_path), exist_ok=True)
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
            "Referer": referer or url
        }
        if CRAWLER_COOKIE:
            headers["Cookie"] = CRAWLER_COOKIE

        safe_url = url
        try:
            url.encode("ascii")
        except UnicodeEncodeError:
            parts = urlsplit(url)
            safe_url = urlunsplit((parts.scheme, parts.netloc, quote(parts.path), parts.query, parts.fragment))

        for attempt in range(1, 4):
            try:
                resp = await session.get(safe_url, headers=headers, impersonate="chrome", timeout=25, allow_redirects=True)
                if resp.status_code == 200 and len(resp.content) >= 512:
                    with open(dest_path, "wb") as f:
                        f.write(resp.content)
                    return True
            except Exception:
                await asyncio.sleep(0.2 * attempt)
        return False

    async def process_job_async(self, job_id, comic_slug, chap_num, chap_url, base_url, session, executor):
        work_dir = os.path.join(TEMP_DIR, f"job_{job_id}")
        raw_dir = os.path.join(work_dir, "raw")
        avif_dir = os.path.join(work_dir, "avif")
        os.makedirs(raw_dir, exist_ok=True)
        os.makedirs(avif_dir, exist_ok=True)

        db = self.get_db()
        try:
            # 1. Fetch chapter page to get image list using curl_cffi
            resp = await session.get(chap_url, impersonate="chrome", timeout=30)
            if resp.status_code != 200:
                raise RuntimeError(f"HTTP {resp.status_code}")
            
            soup = BeautifulSoup(resp.text, "html.parser")
            adapter = StandardHtmlRssAdapter(base_url, base_url)
            img_urls = adapter._parse_chapter_images(soup, chap_url)
            if not img_urls:
                raise RuntimeError("Không tìm thấy ảnh nào trong chương.")

            # 2. Download all images concurrently via asyncio
            dl_tasks = []
            for idx, img_url in enumerate(img_urls):
                raw_path = os.path.join(raw_dir, f"raw_{idx:03d}.img")
                dl_tasks.append(self.download_image_async(session, img_url, raw_path, referer=chap_url))
            
            results = await asyncio.gather(*dl_tasks)
            valid_raw_paths = [
                os.path.join(raw_dir, f"raw_{idx:03d}.img") 
                for idx, success in enumerate(results) if success and os.path.exists(os.path.join(raw_dir, f"raw_{idx:03d}.img"))
            ]

            if not valid_raw_paths:
                raise RuntimeError("Tải toàn bộ ảnh của chương thất bại.")

            # 3. Offload heavy pyvips image processing (slicing & compressing to AVIF) to ThreadPoolExecutor
            loop = asyncio.get_running_loop()
            prepared_pages = await loop.run_in_executor(
                executor,
                lambda: pack_and_compress_chapter_images(
                    valid_raw_paths,
                    avif_dir,
                    max_width=1440,
                    quality=75,
                    effort=0,
                    target_height=3600,
                    max_height=4200,
                )
            )

            if not prepared_pages:
                raise RuntimeError("Nén ảnh AVIF thất bại.")

            # 4. Upload to Telegram using multi-bot pool
            comic_row = db.execute("SELECT id, title FROM comics WHERE slug = ? LIMIT 1", [comic_slug]).fetchone()
            if not comic_row:
                raise RuntimeError(f"Không tìm thấy comic slug {comic_slug}")
            comic_id, comic_title = int(comic_row[0]), str(comic_row[1])

            tg_items = [(p["path"], f"{comic_title} - Ch.{chap_num:g} - P.{idx + 1}") for idx, p in enumerate(prepared_pages)]
            # Run blocking telegram upload in thread executor
            tg_file_ids = await loop.run_in_executor(
                executor,
                lambda: upload_batch_to_telegram(tg_items, parse_bot_tokens(os.getenv("TG_BOT_TOKEN", "")), TG_CHANNEL_ID, chunk_size=10)
            )

            if len(tg_file_ids) != len(prepared_pages) or any(not fid for fid in tg_file_ids):
                raise RuntimeError(f"Upload Telegram thiếu file_id ({len(tg_file_ids)}/{len(prepared_pages)}).")

            # 5. Save to SQLite DB
            pages_compact = [[tg_file_ids[idx], "", int(p["width"]), int(p["height"]), "avif"] for idx, p in enumerate(prepared_pages)]
            pages_json_str = json.dumps(pages_compact, separators=(",", ":"), ensure_ascii=False)

            with self.db_lock:
                cur = db.execute(
                    "INSERT INTO chapters (comic_id, chapter_number, title, pages_json, created_at) VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP) "
                    "ON CONFLICT(comic_id, chapter_number) DO UPDATE SET title = excluded.title, pages_json = excluded.pages_json, created_at = CURRENT_TIMESTAMP RETURNING id",
                    [comic_id, chap_num, f"Chapter {chap_num:g}", pages_json_str]
                )
                chap_id = int(cur.fetchone()[0])
                db.execute("DELETE FROM chapter_pages WHERE chapter_id = ?", [chap_id])
                for idx, p in enumerate(prepared_pages):
                    db.execute(
                        "INSERT INTO chapter_pages (chapter_id, page_index, tg_file_id, gh_fallback_path, width, height, format) VALUES (?, ?, ?, '', ?, ?, 'avif')",
                        [chap_id, idx, tg_file_ids[idx], p["width"], p["height"]]
                    )
                db.execute("UPDATE sync_jobs SET status = 'published' WHERE id = ?", [job_id])
                db.commit()

            logger.info(f"  [OK Async] {comic_slug} Ch.{chap_num:g} ({len(prepared_pages)} trang)")

        except Exception as err:
            with self.db_lock:
                db.execute("UPDATE sync_jobs SET status = 'pending', retry_count = retry_count + 1, error_log = ? WHERE id = ?", [str(err)[:500], job_id])
                db.commit()
            logger.error(f"  [Lỗi job {job_id} - Ch.{chap_num:g}] {err}")
        finally:
            db.close()
            shutil.rmtree(work_dir, ignore_errors=True)

    async def run(self):
        logger.info("[Async Crawler v3] Khởi động hệ thống cào bất đồng bộ toàn phần (asyncio + curl_cffi + pyvips)...")
        db = self.get_db()
        # Lọc bỏ các truyện > 10 chap theo đúng yêu cầu
        jobs = db.execute("""
            SELECT j.id, j.comic_slug, j.chapter_number, j.source_chapter_url, s.base_url 
            FROM sync_jobs j 
            JOIN sync_sources s ON j.source_id = s.id 
            JOIN comics c ON c.slug = j.comic_slug
            JOIN (
                SELECT comic_id FROM chapters GROUP BY comic_id HAVING COUNT(*) <= ?
            ) sub ON sub.comic_id = c.id
            WHERE j.status = 'pending' AND j.retry_count < 3
            ORDER BY c.created_at ASC, j.chapter_number ASC
            LIMIT ?
        """, [SKIP_CHAPTER_THRESHOLD, BATCH_LIMIT]).fetchall()
        db.close()

        if not jobs:
            logger.info("[Async Crawler v3] Không còn pending job nào phù hợp (đã lọc các truyện > 10 chap).")
            return

        logger.info(f"[Async Crawler v3] Đã nạp {len(jobs)} pending jobs. Bắt đầu xử lý đồng thời...")
        executor = ThreadPoolExecutor(max_workers=IMAGE_WORKERS)
        async with AsyncSession() as session:
            # Batch concurrent processing with semaphore control to protect RAM & network
            sem = asyncio.Semaphore(CHAPTER_WORKERS)
            async def bounded_process(job):
                async with sem:
                    await self.process_job_async(job["id"], job["comic_slug"], job["chapter_number"], job["source_chapter_url"], job["base_url"], session, executor)

            await asyncio.gather(*(bounded_process(job) for job in jobs))

        executor.shutdown(wait=True)
        logger.info("[Async Crawler v3] Hoàn thành phiên cào bất đồng bộ!")

if __name__ == "__main__":
    crawler = AsyncComicCrawler()
    asyncio.run(crawler.run())
