# scripts/crawler/sync_manager.py
import os
import sys
import io
import re

_PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)
import time
import zlib
import shutil
import tempfile
import argparse
import threading
from datetime import datetime, timezone
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urlparse
import httpx
import libsql_client
from slugify import slugify
from dotenv import load_dotenv

os.environ.setdefault("VIPS_CONCURRENCY", "1")
try:
    import pyvips
    pyvips.cache_set_max(0)
except Exception:
    pass

try:
    from curl_cffi import requests as curl_requests, CurlHttpVersion
except ImportError:
    curl_requests = None
    CurlHttpVersion = None

from scripts.pipeline.slicer import pack_and_compress_chapter_images
from scripts.pipeline.branding import apply_chapter_branding
from scripts.pipeline.watermark_cleaner import clean_chapter_images
from scripts.pipeline.compressor import compress_to_avif
from scripts.pipeline.uploader import (
    parse_bot_tokens,
    upload_to_telegram,
    upload_to_github_backup,
    upload_batch_to_telegram,
    upload_batch_to_github_backup,
)
from scripts.crawler.adapters.standard import StandardHtmlRssAdapter, SourceBlockedError
from scripts.crawler.domain_resolver import (
    get_cached_origin,
    resolve_live_source_origin,
    rewrite_url_host,
)

load_dotenv()

TURSO_URL = os.getenv("TURSO_DATABASE_URL", "file:comic.db").replace("libsql://", "https://").strip() or "file:comic.db"
TURSO_TOKEN = os.getenv("TURSO_AUTH_TOKEN", "").strip()
TG_BOT_TOKEN = os.getenv("TG_BOT_TOKEN", "")
TG_CHANNEL_ID = os.getenv("TG_STORAGE_CHANNEL_ID", "")
TG_ADMIN_ID = os.getenv("TG_ADMIN_CHAT_ID", "")
GH_TOKEN = os.getenv("GH_TOKEN", "")
GH_BACKUP_REPO = os.getenv("GH_BACKUP_REPO", "")
CRAWLER_COOKIE = os.getenv("CRAWLER_COOKIE", "").strip()
CRAWLER_PROXY = os.getenv("CRAWLER_PROXY", "").strip()
TEMP_DIR = os.path.join(tempfile.gettempdir(), "comic_ingest_work")

CHAPTER_WORKERS = int(os.getenv("CRAWLER_CHAPTER_WORKERS", "64"))
IMAGE_WORKERS = int(os.getenv("CRAWLER_IMAGE_WORKERS", "256"))
SCAN_WORKERS = int(os.getenv("CRAWLER_SCAN_WORKERS", "32"))
DISCOVERY_PAGES = int(os.getenv("CRAWLER_DISCOVERY_PAGES", "30"))
BATCH_LIMIT = int(os.getenv("CRAWLER_BATCH_LIMIT", "1000"))
MAX_COMICS_LIMIT = int(os.getenv("CRAWLER_MAX_COMICS", "500"))
SKIP_CHAPTER_THRESHOLD = int(os.getenv("CRAWLER_SKIP_CHAPTER_COUNT", "0"))
MAX_PENDING_PER_COMIC = int(os.getenv("CRAWLER_MAX_PENDING_PER_COMIC", "0"))
WATCHLIST_SCAN_LIMIT = int(os.getenv("CRAWLER_WATCHLIST_LIMIT", "500"))
MAX_RUNTIME_SECONDS = int(os.getenv("CRAWLER_MAX_RUNTIME_SECONDS", "86400"))
AVIF_MAX_WIDTH = int(os.getenv("AVIF_MAX_WIDTH", "1440"))
AVIF_QUALITY = int(os.getenv("AVIF_QUALITY", "68"))
AVIF_EFFORT = int(os.getenv("AVIF_EFFORT", "0"))
SLICE_TARGET_HEIGHT = int(os.getenv("SLICE_TARGET_HEIGHT", "3600"))
SLICE_MAX_HEIGHT = int(os.getenv("SLICE_MAX_HEIGHT", "4200"))
STRIP_SOURCE_WATERMARKS = os.getenv("STRIP_SOURCE_WATERMARKS", "1").strip() != "0"
BRAND_ENABLE_BANNERS = os.getenv("BRAND_ENABLE_BANNERS", "1").strip() != "0"
CLEAN_INPAGE_WATERMARKS = os.getenv("CLEAN_INPAGE_WATERMARKS", "0").strip() != "0"
GH_IMAGE_BACKUP = os.getenv("CRAWLER_GH_IMAGE_BACKUP", "0").strip() != "0"
REQUEST_DELAY_SECONDS = float(os.getenv("CRAWLER_REQUEST_DELAY", "0.0"))
PERIODIC_BACKUP_MINS = int(os.getenv("CRAWLER_PERIODIC_BACKUP_MINS", "15"))
CONTINUOUS_MODE = os.getenv("CRAWLER_CONTINUOUS", "1").strip() == "1"

_DB_LOCK = threading.Lock()
_STATE_LOCK = threading.Lock()
_ADAPTER_LOCK = threading.Lock()
_ADAPTER_CACHE: dict[str, StandardHtmlRssAdapter] = {}
_TLS = threading.local()
_DOWNLOAD_POOL = ThreadPoolExecutor(max_workers=max(16, IMAGE_WORKERS))


class ImageNotFoundError(RuntimeError):
    pass


class HostCircuitBreaker:
    """Ngắt cầu dao cho từng tên miền nếu bị chặn (403/429/503/Cloudflare) liên tiếp."""

    def __init__(self, threshold: int = 3):
        self.threshold = threshold
        self._lock = threading.Lock()
        self._counts: dict[str, int] = defaultdict(int)
        self._tripped: dict[str, str] = {}

    def is_open(self, url_or_host: str) -> bool:
        host = urlparse(url_or_host).netloc.lower() if "://" in url_or_host else url_or_host.lower()
        with self._lock:
            return host in self._tripped

    def record_success(self, url_or_host: str):
        host = urlparse(url_or_host).netloc.lower() if "://" in url_or_host else url_or_host.lower()
        with self._lock:
            self._counts[host] = 0

    def record_block(self, url_or_host: str, reason: str) -> bool:
        host = urlparse(url_or_host).netloc.lower() if "://" in url_or_host else url_or_host.lower()
        with self._lock:
            self._counts[host] += 1
            if self._counts[host] >= self.threshold and host not in self._tripped:
                self._tripped[host] = reason
                return True
            return False

    def tripped_hosts(self) -> dict[str, str]:
        with self._lock:
            return dict(self._tripped)


def _is_dns_error(err: Exception) -> bool:
    msg = str(err).lower()
    return any(
        tok in msg
        for tok in (
            "could not resolve host",
            "name or service not known",
            "nodename nor servname",
            "getaddrinfo failed",
            "temporary failure in name resolution",
        )
    )


def _parse_utc_ts(raw: str | None) -> float | None:
    if not raw:
        return None
    s = str(raw).strip()
    if not s:
        return None
    try:
        if "T" not in s:
            s = s.replace(" ", "T")
        if not s.endswith("Z") and "+" not in s:
            s += "+00:00"
        return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
    except Exception:
        return None


def _get_curl_session():
    if curl_requests is None:
        return None
    sess = getattr(_TLS, "curl_session", None)
    if sess is None:
        sess = curl_requests.Session()
        _TLS.curl_session = sess
    return sess


_IMG_HTTPX = httpx.Client(
    timeout=30.0,
    follow_redirects=True,
    proxy=CRAWLER_PROXY or None,
    limits=httpx.Limits(
        max_connections=max(64, IMAGE_WORKERS * 3),
        max_keepalive_connections=max(32, IMAGE_WORKERS * 2),
    ),
)


import sqlite3


class _LocalResult:
    def __init__(self, rows, last_insert_rowid=None, rows_affected=0):
        self.rows = rows
        self.last_insert_rowid = last_insert_rowid
        self.rows_affected = rows_affected


class LocalSqliteClient:
    def __init__(self, db_path: str):
        self.conn = sqlite3.connect(db_path, check_same_thread=False, timeout=30.0)
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA synchronous=OFF")
        self.conn.execute("PRAGMA cache_size=-128000")
        self.conn.execute("PRAGMA temp_store=MEMORY")
        self.conn.execute("PRAGMA mmap_size=536870912")

    def execute(self, sql: str, params=None):
        cur = self.conn.cursor()
        cur.execute(sql, params or [])
        if cur.description:
            rows = cur.fetchall()
        else:
            rows = []
            self.conn.commit()
        return _LocalResult(rows, cur.lastrowid, cur.rowcount)

    def batch(self, stmts):
        results = []
        cur = self.conn.cursor()
        for item in stmts:
            if isinstance(item, tuple):
                sql, params = item[0], item[1] if len(item) > 1 else []
            else:
                sql, params = item, []
            cur.execute(sql, params or [])
            rows = cur.fetchall() if cur.description else []
            results.append(_LocalResult(rows, cur.lastrowid, cur.rowcount))
        self.conn.commit()
        return results

    def close(self):
        self.conn.close()


def get_db():
    u = TURSO_URL if TURSO_URL else "file:comic.db"
    if u.startswith("file:") or u.startswith("sqlite:"):
        db_path = u.replace("file://", "").replace("file:", "").replace("sqlite://", "").replace("sqlite:", "") or "comic.db"
        if not os.path.isabs(db_path):
            db_path = os.path.join(_PROJECT_ROOT, db_path)
        return LocalSqliteClient(db_path)
    return libsql_client.create_client_sync(url=u, auth_token=TURSO_TOKEN or None)


def db_exec(db_state: dict, sql: str, args: list | None = None):
    params = args or []
    with _DB_LOCK:
        last_err = None
        for attempt in range(1, 4):
            try:
                return db_state["client"].execute(sql, params)
            except Exception as err:
                if "duplicate column name" in str(err).lower() or "already exists" in str(err).lower():
                    raise
                last_err = err
                try:
                    db_state["client"].close()
                except Exception:
                    pass
                time.sleep(0.3 * attempt)
                db_state["client"] = get_db()
        raise RuntimeError(f"SQL lỗi sau 3 lần thử: {last_err}")


def db_batch(db_state: dict, stmts: list[tuple[str, list]]):
    if not stmts:
        return
    with _DB_LOCK:
        last_err = None
        for attempt in range(1, 4):
            try:
                return db_state["client"].batch(stmts)
            except Exception as err:
                last_err = err
                try:
                    db_state["client"].close()
                except Exception:
                    pass
                time.sleep(0.3 * attempt)
                db_state["client"] = get_db()
        raise RuntimeError(f"Turso Batch SQL lỗi sau 3 lần thử: {last_err}")


def ensure_watchlist_schema(db_state: dict):
    """Tự động tạo bảng authors, cột comics.author_id và bảng comic_watchlists trên Turso nếu chưa có."""
    db_exec(
        db_state,
        """
        CREATE TABLE IF NOT EXISTS authors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slug TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL
        )
        """,
    )
    try:
        db_exec(db_state, "ALTER TABLE comics ADD COLUMN author_id INTEGER DEFAULT NULL")
    except Exception:
        pass
    try:
        db_exec(db_state, "ALTER TABLE comics ADD COLUMN translator TEXT DEFAULT ''")
    except Exception:
        pass
    db_exec(
        db_state,
        """
        CREATE TABLE IF NOT EXISTS translators (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slug TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL
        )
        """,
    )
    for col_sql in (
        "ALTER TABLE comics ADD COLUMN translator_id INTEGER DEFAULT NULL",
        "ALTER TABLE comics ADD COLUMN doujinshi TEXT DEFAULT ''",
        "ALTER TABLE comics ADD COLUMN characters TEXT DEFAULT ''",
    ):
        try:
            db_exec(db_state, col_sql)
        except Exception:
            pass
    try:
        db_exec(db_state, "ALTER TABLE comics ADD COLUMN likes_count INTEGER DEFAULT 0")
    except Exception:
        pass
    db_exec(db_state, "CREATE INDEX IF NOT EXISTS idx_comics_author ON comics(author_id)")
    db_exec(
        db_state,
        """
        CREATE TABLE IF NOT EXISTS comic_watchlists (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            comic_id INTEGER NOT NULL UNIQUE,
            source_id INTEGER NOT NULL,
            source_comic_url TEXT NOT NULL,
            last_known_chapter REAL DEFAULT 0,
            avg_release_hours REAL DEFAULT 168,
            check_interval_mins INTEGER DEFAULT 60,
            priority INTEGER DEFAULT 5,
            next_check_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            last_checked_at DATETIME,
            last_new_chapter_at DATETIME,
            consecutive_errors INTEGER DEFAULT 0,
            status TEXT DEFAULT 'active',
            FOREIGN KEY (comic_id) REFERENCES comics(id) ON DELETE CASCADE,
            FOREIGN KEY (source_id) REFERENCES sync_sources(id) ON DELETE CASCADE
        )
        """,
    )
    db_exec(
        db_state,
        """
        CREATE TABLE IF NOT EXISTS site_settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL DEFAULT '',
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """,
    )
    db_exec(
        db_state,
        "CREATE INDEX IF NOT EXISTS idx_watchlist_due ON comic_watchlists(status, next_check_at ASC, priority DESC)",
    )
    try:
        db_exec(db_state, "ALTER TABLE sync_jobs ADD COLUMN chapter_title TEXT DEFAULT ''")
    except Exception:
        pass
    try:
        db_exec(db_state, "ALTER TABLE chapters ADD COLUMN pages_json TEXT DEFAULT '[]'")
    except Exception:
        pass


def refresh_source_domains(db_state: dict):
    """Kiểm tra tên miền các nguồn đang bật; tự động failover sang TLD/mirror mới nếu web nguồn đổi đuôi (.com -> .love, v.v.)."""
    sources = db_exec(db_state, "SELECT id, name, base_url, feed_url FROM sync_sources WHERE is_active = 1").rows
    for row in sources:
        src_id, src_name, base_url, feed_url = int(row[0]), str(row[1]), str(row[2]), str(row[3])
        live_base, live_feed, changed = resolve_live_source_origin(base_url, feed_url)
        if not changed:
            continue
        old_host = urlparse(base_url).netloc.lower()
        new_host = urlparse(live_base).netloc.lower()
        db_exec(
            db_state,
            "UPDATE sync_sources SET base_url = ?, feed_url = ? WHERE id = ?",
            [live_base, live_feed or feed_url, src_id],
        )
        wl_rows = db_exec(
            db_state,
            "SELECT id, source_comic_url FROM comic_watchlists WHERE source_id = ?",
            [src_id],
        ).rows
        for w_id, w_url in wl_rows:
            if old_host and old_host in str(w_url).lower():
                db_exec(
                    db_state,
                    "UPDATE comic_watchlists SET source_comic_url = ? WHERE id = ?",
                    [rewrite_url_host(str(w_url), live_base), int(w_id)],
                )
        job_rows = db_exec(
            db_state,
            "SELECT id, source_chapter_url FROM sync_jobs WHERE source_id = ? AND status = 'pending'",
            [src_id],
        ).rows
        if job_rows:
            stmts = [
                (
                    "UPDATE sync_jobs SET source_chapter_url = ? WHERE id = ?",
                    [rewrite_url_host(str(j_url), live_base), int(j_id)],
                )
                for j_id, j_url in job_rows
                if old_host and old_host in str(j_url).lower()
            ]
            if stmts:
                db_batch(db_state, stmts)
        print(f"[Domain Failover DB] Đã cập nhật nguồn '{src_name}' ({old_host} -> {new_host}) trong sync_sources, watchlists và sync_jobs.")


def compute_adaptive_schedule(
    *,
    comic_status: str,
    found_new_chapters: bool,
    avg_release_hours: float,
    last_new_chapter_ts: float | None,
    views_day: int,
    consecutive_errors: int,
) -> tuple[float, int, int, str]:
    """
    Tính toán lịch kiểm tra thích ứng:
    - Trả về (new_avg_release_hours, next_interval_mins, priority, watchlist_status)
    """
    now_ts = time.time()
    avg_h = max(6.0, min(720.0, float(avg_release_hours or 168.0)))

    # Tính priority dựa trên lượt xem ngày của độc giả VinaReader
    if views_day >= 500:
        priority = 10
    elif views_day >= 100:
        priority = 8
    elif views_day >= 20:
        priority = 6
    else:
        priority = 5

    if comic_status == "completed":
        return avg_h, 2880, 1, "completed"

    if consecutive_errors >= 5:
        return avg_h, 720, max(1, priority - 3), "active"
    if consecutive_errors > 0:
        backoff = min(360, 45 * (2 ** (consecutive_errors - 1)))
        return avg_h, int(backoff), priority, "active"

    if found_new_chapters:
        if last_new_chapter_ts is not None:
            elapsed_h = max(1.0, (now_ts - last_new_chapter_ts) / 3600.0)
            if elapsed_h <= 720.0:
                avg_h = round(avg_h * 0.65 + elapsed_h * 0.35, 2)
        # Vừa ra chap mới -> kiểm tra sát trong 30 phút (hay có chap đôi / nhóm dịch up liên tiếp)
        return avg_h, 30, min(10, priority + 2), "active"

    # Không có chap mới trong lần quét này
    hours_since_new = ((now_ts - last_new_chapter_ts) / 3600.0) if last_new_chapter_ts else 24.0

    if hours_since_new <= 24.0:
        interval = 45
    elif hours_since_new >= 720.0:  # > 30 ngày không có chap mới
        interval = 1440
        priority = max(2, priority - 2)
    else:
        # Gần sát chu kỳ ra chap dự kiến thì siết lịch xuống 30 phút
        remaining_h = avg_h - hours_since_new
        if remaining_h <= 6.0:
            interval = 30
        elif remaining_h <= 24.0:
            interval = 120
        else:
            interval = 360

    return avg_h, interval, priority, "active"


def upsert_watchlist(
    db_state: dict,
    *,
    comic_id: int,
    source_id: int,
    source_comic_url: str,
    latest_chap: float,
    comic_status: str,
    found_new_chapters: bool,
):
    row_res = db_exec(
        db_state,
        """
        SELECT w.avg_release_hours, w.last_new_chapter_at, w.consecutive_errors, c.views_day
        FROM comics c
        LEFT JOIN comic_watchlists w ON w.comic_id = c.id
        WHERE c.id = ? LIMIT 1
        """,
        [comic_id],
    )
    if row_res.rows:
        prev_avg = float(row_res.rows[0][0] or 168.0)
        last_new_ts = _parse_utc_ts(row_res.rows[0][1])
        views_day = int(row_res.rows[0][3] or 0)
    else:
        prev_avg, last_new_ts, views_day = 168.0, None, 0

    new_avg, interval_mins, priority, wl_status = compute_adaptive_schedule(
        comic_status=comic_status,
        found_new_chapters=found_new_chapters,
        avg_release_hours=prev_avg,
        last_new_chapter_ts=last_new_ts,
        views_day=views_day,
        consecutive_errors=0,
    )

    if found_new_chapters:
        db_exec(
            db_state,
            """
            INSERT INTO comic_watchlists (
                comic_id, source_id, source_comic_url, last_known_chapter,
                avg_release_hours, check_interval_mins, priority,
                next_check_at, last_checked_at, last_new_chapter_at, consecutive_errors, status
            ) VALUES (
                ?, ?, ?, ?, ?, ?, ?,
                datetime('now', '+' || ? || ' minutes'), CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, 0, ?
            )
            ON CONFLICT(comic_id) DO UPDATE SET
                source_id = excluded.source_id,
                source_comic_url = excluded.source_comic_url,
                last_known_chapter = MAX(comic_watchlists.last_known_chapter, excluded.last_known_chapter),
                avg_release_hours = excluded.avg_release_hours,
                check_interval_mins = excluded.check_interval_mins,
                priority = excluded.priority,
                next_check_at = excluded.next_check_at,
                last_checked_at = CURRENT_TIMESTAMP,
                last_new_chapter_at = CURRENT_TIMESTAMP,
                consecutive_errors = 0,
                status = excluded.status
            """,
            [comic_id, source_id, source_comic_url, latest_chap, new_avg, interval_mins, priority, interval_mins, wl_status],
        )
    else:
        db_exec(
            db_state,
            """
            INSERT INTO comic_watchlists (
                comic_id, source_id, source_comic_url, last_known_chapter,
                avg_release_hours, check_interval_mins, priority,
                next_check_at, last_checked_at, last_new_chapter_at, consecutive_errors, status
            ) VALUES (
                ?, ?, ?, ?, ?, ?, ?,
                datetime('now', '+' || ? || ' minutes'), CURRENT_TIMESTAMP, NULL, 0, ?
            )
            ON CONFLICT(comic_id) DO UPDATE SET
                source_id = excluded.source_id,
                source_comic_url = excluded.source_comic_url,
                last_known_chapter = MAX(comic_watchlists.last_known_chapter, excluded.last_known_chapter),
                avg_release_hours = excluded.avg_release_hours,
                check_interval_mins = excluded.check_interval_mins,
                priority = excluded.priority,
                next_check_at = excluded.next_check_at,
                last_checked_at = CURRENT_TIMESTAMP,
                consecutive_errors = 0,
                status = excluded.status
            """,
            [comic_id, source_id, source_comic_url, latest_chap, new_avg, interval_mins, priority, interval_mins, wl_status],
        )


def mark_watchlist_error(db_state: dict, watchlist_id: int):
    row = db_exec(db_state, "SELECT consecutive_errors FROM comic_watchlists WHERE id = ? LIMIT 1", [watchlist_id]).rows
    errs = (int(row[0][0]) if row else 0) + 1
    backoff_mins = min(720, 45 * (2 ** min(errs - 1, 4)))
    db_exec(
        db_state,
        """
        UPDATE comic_watchlists
        SET consecutive_errors = ?,
            last_checked_at = CURRENT_TIMESTAMP,
            next_check_at = datetime('now', '+' || ? || ' minutes')
        WHERE id = ?
        """,
        [errs, backoff_mins, watchlist_id],
    )


def heal_stale_failed_jobs(db_state: dict, force_all: bool = False) -> int:
    """Tự động hồi sinh các job lỗi cũ (> 12h) để thử cào lại khi CDN nguồn ổn định."""
    try:
        if force_all:
            count_res = db_exec(db_state, "SELECT COUNT(*) FROM sync_jobs WHERE status = 'pending' AND retry_count >= 3")
            count = int(count_res.rows[0][0]) if count_res.rows else 0
            if count > 0:
                db_exec(db_state, "UPDATE sync_jobs SET retry_count = 0 WHERE status = 'pending' AND retry_count >= 3")
            return count

        count_res = db_exec(
            db_state,
            "SELECT COUNT(*) FROM sync_jobs WHERE status = 'pending' AND retry_count >= 3 AND created_at <= datetime('now', '-12 hours')",
        )
        count = int(count_res.rows[0][0]) if count_res.rows else 0
        if count > 0:
            db_exec(
                db_state,
                "UPDATE sync_jobs SET retry_count = 0, created_at = CURRENT_TIMESTAMP WHERE status = 'pending' AND retry_count >= 3 AND created_at <= datetime('now', '-12 hours')",
            )
        return count
    except Exception as e:
        print(f"[Cảnh báo heal_stale_failed_jobs] {e}")
        return 0


def send_admin_telegram(message: str):
    tokens = parse_bot_tokens(TG_BOT_TOKEN)
    if not tokens or not TG_ADMIN_ID:
        return
    for tok in tokens:
        try:
            url = f"https://api.telegram.org/bot{tok}/sendMessage"
            with httpx.Client(timeout=15.0) as client:
                res = client.post(url, json={"chat_id": TG_ADMIN_ID, "text": message, "parse_mode": "HTML"})
                if res.status_code == 200:
                    return
        except Exception as e:
            print(f"[Cảnh báo] Không gửi được thông báo Telegram: {e}")


def _split_image_candidates(packed_url: str) -> tuple[list[str], list[str]]:
    explicit: list[str] = []
    guessed: list[str] = []
    for u in (x.strip() for x in packed_url.split("|") if x.strip()):
        if u not in explicit:
            explicit.append(u)
        m = re.match(r"^(https?://(?:img|cdn|sv)(\d+)\.[^/]+)(/.+)$", u, re.IGNORECASE)
        if m:
            host_tpl = re.sub(r"^(https?://(?:img|cdn|sv))\d+", r"\g<1>{}", m.group(1), flags=re.IGNORECASE)
            for idx in (1, 2, 3, 4):
                alt = f"{host_tpl.format(idx)}{m.group(3)}"
                if alt not in explicit and alt not in guessed:
                    guessed.append(alt)
    return explicit, guessed


def _download_single_url(url: str, dest_path: str, referer: str = ""):
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    p = urlparse(referer) if referer else None
    p_url = urlparse(url)
    fallback_ref = f"{p_url.scheme}://{p_url.netloc}/" if (p_url.scheme and p_url.netloc) else ""
    root_ref = f"{p.scheme}://{p.netloc}/" if (p and p.scheme and p.netloc) else fallback_ref
    refs = list(dict.fromkeys([r for r in (referer, root_ref, "") if r is not None])) if referer else [root_ref, ""]
    profiles = ["chrome", "edge", "safari"]
    last_err = None
    curl_sess = _get_curl_session()

    for attempt in range(1, 5):
        if attempt > 1:
            time.sleep(0.3 * attempt)
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
            "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8",
            "Sec-Fetch-Dest": "image",
            "Sec-Fetch-Mode": "no-cors",
            "Sec-Fetch-Site": "cross-site",
        }
        ref = refs[(attempt - 1) % len(refs)]
        if ref:
            headers["Referer"] = ref
        if CRAWLER_COOKIE:
            headers["Cookie"] = CRAWLER_COOKIE

        try:
            safe_url = url
            try:
                url.encode("ascii")
            except UnicodeEncodeError:
                from urllib.parse import quote
                safe_url = quote(url, safe="/:?=&%_+")

            res = None
            if curl_sess is not None:
                proxies = {"http": CRAWLER_PROXY, "https": CRAWLER_PROXY} if CRAWLER_PROXY else None
                try:
                    res = curl_sess.get(
                        safe_url,
                        headers=headers,
                        impersonate=profiles[(attempt - 1) % len(profiles)],
                        http_version=CurlHttpVersion.V1_1,
                        timeout=30,
                        allow_redirects=True,
                        proxies=proxies,
                    )
                except Exception as curl_err:
                    if _is_dns_error(curl_err):
                        res = _IMG_HTTPX.get(safe_url, headers=headers)
                    else:
                        raise
            else:
                res = _IMG_HTTPX.get(safe_url, headers=headers)

            if res.status_code in (404, 410):
                raise ImageNotFoundError(f"HTTP {res.status_code} ({url})")
            if res.status_code in (403, 429):
                # Fallback to standard httpx client on 403/429
                res2 = _IMG_HTTPX.get(url, headers=headers)
                if res2.status_code == 200:
                    res = res2

            res.raise_for_status()
            if len(res.content) < 512:
                raise RuntimeError(f"Dữ liệu ảnh quá nhỏ ({len(res.content)} bytes)")
            ctype = (res.headers.get("content-type") or "").lower()
            head = res.content[:16]
            if "text/html" in ctype or head.lstrip().lower().startswith((b"<!doctype", b"<html")):
                raise RuntimeError(f"Server trả về HTML thay vì ảnh ({ctype})")
            is_known_img = (
                head.startswith(b"\xff\xd8\xff")  # JPEG
                or head.startswith(b"\x89PNG\r\n\x1a\n")  # PNG
                or (head[:4] == b"RIFF" and head[8:12] == b"WEBP")  # WebP
                or head.startswith((b"GIF87a", b"GIF89a"))  # GIF
                or b"ftypavif" in res.content[:32]
                or b"ftypavis" in res.content[:32]
            )
            if not is_known_img:
                try:
                    from PIL import Image as _PILImage
                    with _PILImage.open(io.BytesIO(res.content)) as _im:
                        _im.verify()
                except Exception as img_err:
                    raise RuntimeError(f"Dữ liệu tải về không phải ảnh hợp lệ: {img_err}")
            with open(dest_path, "wb") as f:
                f.write(res.content)
            return
        except ImageNotFoundError:
            raise
        except Exception as e:
            last_err = e
            if _is_dns_error(e):
                break

    raise RuntimeError(f"Tải ảnh thất bại ({url}): {last_err}")


def download_image(packed_url: str, dest_path: str, referer: str = ""):
    explicit_urls, guessed_urls = _split_image_candidates(packed_url)
    last_err = None
    explicit_all_404 = True

    for cand_url in explicit_urls:
        try:
            _download_single_url(cand_url, dest_path, referer=referer)
            return
        except ImageNotFoundError as nf_err:
            last_err = nf_err
        except Exception as err:
            explicit_all_404 = False
            last_err = err

    for cand_url in guessed_urls:
        try:
            _download_single_url(cand_url, dest_path, referer=referer)
            return
        except ImageNotFoundError:
            pass
        except Exception as err:
            if not _is_dns_error(err):
                last_err = err

    if explicit_all_404:
        raise ImageNotFoundError(f"Ảnh không tồn tại trên CDN ({explicit_urls[0]}): {last_err}")
    raise RuntimeError(f"Tải ảnh thất bại ({explicit_urls[0]}): {last_err}")


def normalize_vn_slug(title: str) -> str:
    return slugify(title.replace("Đ", "D").replace("đ", "d"))


def _get_cached_adapter(origin: str, feed_url: str = "") -> StandardHtmlRssAdapter:
    key = origin.rstrip("/")
    with _ADAPTER_LOCK:
        ad = _ADAPTER_CACHE.get(key)
        if ad is None:
            ad = StandardHtmlRssAdapter(key, feed_url or key, delay_seconds=REQUEST_DELAY_SECONDS)
            _ADAPTER_CACHE[key] = ad
        return ad


def _upload_cover(detail, slug: str, page_url: str) -> tuple[str, str]:
    if not detail.cover_url:
        return "", ""
    try:
        raw_cover = os.path.join(TEMP_DIR, f"{slug}_cover_raw.img")
        avif_cover = os.path.join(TEMP_DIR, f"{slug}_cover.avif")
        download_image(detail.cover_url, raw_cover, referer=page_url)
        compress_to_avif(raw_cover, avif_cover, max_width=720, quality=80, effort=AVIF_EFFORT)
        tg_id = upload_to_telegram(avif_cover, TG_BOT_TOKEN, TG_CHANNEL_ID, caption=f"Cover: {detail.title}")
        gh_path = upload_to_github_backup(avif_cover, f"covers/{slug}.avif", GH_BACKUP_REPO, GH_TOKEN) if GH_IMAGE_BACKUP else ""
        return tg_id, gh_path
    except Exception as e:
        print(f"[Lỗi ảnh bìa] {detail.title}: {e}")
        return "", ""


def sync_translator(db_state: dict, translator_name: str) -> int | None:
    clean_name = re.sub(r"\s+", " ", (translator_name or "")).strip()
    if not clean_name or clean_name.lower() in {"đang cập nhật", "updating", "unknown", "n/a", "chưa rõ", "-"}:
        return None
    primary = clean_name.split(",")[0].strip()
    t_slug = normalize_vn_slug(primary)
    if not t_slug:
        return None
    db_exec(db_state, "INSERT OR IGNORE INTO translators (slug, name) VALUES (?, ?)", [t_slug, primary])
    row = db_exec(db_state, "SELECT id FROM translators WHERE slug = ? LIMIT 1", [t_slug]).rows
    return int(row[0][0]) if row else None


def sync_author(db_state: dict, author_name: str) -> int | None:
    clean_name = re.sub(r"\s+", " ", (author_name or "")).strip()
    if not clean_name or clean_name.lower() in {"đang cập nhật", "updating", "unknown", "n/a", "chưa rõ", "-"}:
        return None
    primary = clean_name.split(",")[0].strip()
    a_slug = normalize_vn_slug(primary)
    if not a_slug:
        return None
    db_exec(db_state, "INSERT OR IGNORE INTO authors (slug, name) VALUES (?, ?)", [a_slug, primary])
    row = db_exec(db_state, "SELECT id FROM authors WHERE slug = ? LIMIT 1", [a_slug]).rows
    return int(row[0][0]) if row else None


GENRE_ALIAS_MAP: dict[str, tuple[str, str]] = {
    "action": ("hanh-dong", "Hành Động"),
    "adventure": ("phieu-luu", "Phiêu Lưu"),
    "comedy": ("hai-huoc", "Hài Hước"),
    "drama": ("drama", "Drama"),
    "fantasy": ("gia-tuong", "Giả Tưởng"),
    "horror": ("kinh-di", "Kinh Dị"),
    "mystery": ("trinh-tham", "Trinh Thám"),
    "romance": ("ngon-tinh", "Ngôn Tình"),
    "school-life": ("hoc-duong", "Học Đường"),
    "school": ("hoc-duong", "Học Đường"),
    "slice-of-life": ("doi-thuong", "Đời Thường"),
    "sports": ("the-thao", "Thể Thao"),
    "martial-arts": ("vo-thuat", "Võ Thuật"),
    "historical": ("co-dai", "Cổ Đại"),
    "harem": ("hau-cung", "Hậu Cung"),
    "isekai": ("chuyen-sinh", "Chuyển Sinh"),
    "reincarnation": ("trong-sinh", "Trọng Sinh"),
    "system": ("he-thong", "Hệ Thống"),
    "yaoi": ("dam-my", "Đam Mỹ"),
    "bl": ("dam-my", "Đam Mỹ"),
    "yuri": ("bach-hop", "Bách Hợp"),
    "gl": ("bach-hop", "Bách Hợp"),
    "oneshot": ("one-shot", "One Shot"),
    "webtoon": ("manhwa", "Manhwa"),
    "truyen-mau": ("truyen-mau", "Truyện Màu"),
    "tu-tien": ("tu-tien", "Tu Tiên"),
    "xuyen-khong": ("chuyen-sinh", "Chuyển Sinh"),
    "huyen-huyen": ("gia-tuong", "Giả Tưởng"),
    "shounen": ("shounen", "Shounen"),
    "shoujo": ("shoujo", "Shoujo"),
    "seinen": ("seinen", "Seinen"),
    "supernatural": ("sieu-nhien", "Siêu Nhiên"),
}


def sync_comic_genres(db_state: dict, comic_id: int, raw_genres: list[str]):
    if not raw_genres:
        return
    for raw_genre in raw_genres:
        clean_name = re.sub(r"\s+", " ", (raw_genre or "")).strip(" ,;-|#")
        if not clean_name:
            continue
        raw_slug = normalize_vn_slug(clean_name)
        if not raw_slug:
            continue
        if raw_slug in GENRE_ALIAS_MAP:
            g_slug, canonical_name = GENRE_ALIAS_MAP[raw_slug]
        else:
            g_slug, canonical_name = raw_slug, clean_name
        db_exec(db_state, "INSERT OR IGNORE INTO genres (slug, name) VALUES (?, ?)", [g_slug, canonical_name])
        g_row = db_exec(
            db_state,
            "SELECT id FROM genres WHERE slug = ? OR lower(name) = lower(?) LIMIT 1",
            [g_slug, canonical_name],
        ).rows
        if g_row:
            db_exec(
                db_state,
                "INSERT OR IGNORE INTO comic_genres (comic_id, genre_id) VALUES (?, ?)",
                [comic_id, int(g_row[0][0])],
            )


def ensure_comic_exists(db_state: dict, detail, page_url: str) -> tuple[int, str, bool]:
    clean_title = re.sub(r"\s+", " ", (detail.title or "")).strip()
    low_title = clean_title.lower()
    if not clean_title or low_title in {"just a moment...", "404 not found", "page not found", "access denied", "error"}:
        raise RuntimeError(f"Tiêu đề truyện không hợp lệ tại {page_url}: '{clean_title}'")
    detail.title = clean_title
    slug = normalize_vn_slug(clean_title)
    if not slug:
        raise RuntimeError(f"Không tạo được slug hợp lệ cho truyện '{clean_title}'")
    author_id = sync_author(db_state, getattr(detail, "author", ""))
    translator = getattr(detail, "translator", "")
    translator_id = sync_translator(db_state, translator)
    doujinshi = getattr(detail, "doujinshi", "")
    characters = getattr(detail, "characters", "")
    likes_count = getattr(detail, "likes_count", 0)

    existing = db_exec(
        db_state,
        "SELECT id, cover_file_id, status, description, alt_titles, author_id, translator, translator_id, doujinshi, characters, likes_count FROM comics WHERE slug = ? LIMIT 1",
        [slug],
    )
    if existing.rows:
        comic_id = int(existing.rows[0][0])
        old_cover = str(existing.rows[0][1] or "")
        old_status = str(existing.rows[0][2] or "ongoing")
        old_desc = str(existing.rows[0][3] or "")
        old_alt = str(existing.rows[0][4] or "")
        old_author_id = existing.rows[0][5]
        old_translator = str(existing.rows[0][6] or "")
        old_translator_id = existing.rows[0][7]
        old_doujinshi = str(existing.rows[0][8] or "")
        old_characters = str(existing.rows[0][9] or "")

        updates = []
        params = []
        if not old_cover and detail.cover_url:
            tg_id, gh_path = _upload_cover(detail, slug, page_url)
            if tg_id or gh_path:
                updates.extend(["cover_file_id = ?", "cover_gh_path = ?"])
                params.extend([tg_id, gh_path])
        if detail.status and detail.status != old_status:
            updates.append("status = ?")
            params.append(detail.status)
        if not old_desc and detail.description:
            updates.append("description = ?")
            params.append(detail.description)
        if not old_alt and detail.alt_titles:
            updates.append("alt_titles = ?")
            params.append(detail.alt_titles)
        if author_id is not None and not old_author_id:
            updates.append("author_id = ?")
            params.append(author_id)
        if translator and not old_translator:
            updates.append("translator = ?")
            params.append(translator)
        if translator_id is not None and not old_translator_id:
            updates.append("translator_id = ?")
            params.append(translator_id)
        if doujinshi and not old_doujinshi:
            updates.append("doujinshi = ?")
            params.append(doujinshi)
        if characters and not old_characters:
            updates.append("characters = ?")
            params.append(characters)
        if likes_count > 0:
            updates.append("likes_count = ?")
            params.append(likes_count)

        if updates:
            params.append(comic_id)
            db_exec(db_state, f"UPDATE comics SET {', '.join(updates)} WHERE id = ?", params)

        sync_comic_genres(db_state, comic_id, detail.genres)
        return comic_id, slug, False

    tg_id, gh_path = _upload_cover(detail, slug, page_url)
    db_exec(
        db_state,
        "INSERT INTO comics (slug, title, alt_titles, description, cover_file_id, cover_gh_path, status, author_id, translator, translator_id, doujinshi, characters, likes_count) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [slug, detail.title, detail.alt_titles, detail.description, tg_id, gh_path, detail.status, author_id, translator, translator_id, doujinshi, characters, likes_count],
    )
    comic_id = int(db_exec(db_state, "SELECT id FROM comics WHERE slug = ? LIMIT 1", [slug]).rows[0][0])
    sync_comic_genres(db_state, comic_id, detail.genres)
    return comic_id, slug, True


def _download_raw_task(
    raw_idx: int,
    img_url: str,
    chap_url: str,
    raw_dir: str,
) -> tuple[int, str | None, str, str | None]:
    raw_path = os.path.join(raw_dir, f"raw_{raw_idx:03d}.img")
    try:
        download_image(img_url, raw_path, referer=chap_url)
        return raw_idx, raw_path, img_url, None
    except ImageNotFoundError as nf_err:
        return raw_idx, None, img_url, str(nf_err)


def _process_job(
    db_state: dict,
    job,
    single_comic_url: str,
    comic_cache: dict[str, tuple[int, str]],
    published_by_comic: dict[str, list[float]],
    pending_gh_files: list[tuple[str, str]],
    breaker: HostCircuitBreaker,
    stop_event: threading.Event,
    run_t0: float,
):
    stop_buffer = min(300.0, MAX_RUNTIME_SECONDS * 0.15)
    if stop_event.is_set() or (time.monotonic() - run_t0) >= max(30.0, MAX_RUNTIME_SECONDS - stop_buffer):
        stop_event.set()
        return

    t0 = time.time()
    job_id, comic_slug, chap_num, chap_url = int(job[0]), str(job[2]), float(job[3]), get_cached_origin(str(job[4]))
    p = urlparse(chap_url)
    chap_origin = f"{p.scheme}://{p.netloc}" if (p.scheme and p.netloc) else get_cached_origin(str(job[5]))

    if breaker.is_open(chap_origin):
        print(f"  [Bỏ qua - Circuit Open] {comic_slug} Ch.{chap_num:g} ({chap_origin})")
        return

    work_dir = os.path.join(TEMP_DIR, f"job_{job_id}")
    raw_dir = os.path.join(work_dir, "raw")
    avif_dir = os.path.join(work_dir, "avif")
    chapter_id = None
    keep_work_dir = False

    try:
        adapter = _get_cached_adapter(chap_origin, chap_origin)
        img_urls = adapter.fetch_chapter_images(chap_url, referer_url=single_comic_url or chap_origin)
        breaker.record_success(chap_origin)
        if not img_urls:
            raise RuntimeError("Không tìm thấy ảnh nào trong chương.")

        with _STATE_LOCK:
            cached = comic_cache.get(comic_slug)
        if cached is None:
            comic_row = db_exec(db_state, "SELECT id, title FROM comics WHERE slug = ? LIMIT 1", [comic_slug]).rows[0]
            cached = (int(comic_row[0]), str(comic_row[1]))
            with _STATE_LOCK:
                comic_cache[comic_slug] = cached
        comic_id, comic_title = cached

        dl_futures = [
            _DOWNLOAD_POOL.submit(_download_raw_task, idx, url, chap_url, raw_dir)
            for idx, url in enumerate(img_urls)
        ]
        dl_results = [fut.result() for fut in dl_futures]

        dl_results.sort(key=lambda r: r[0])
        valid_raw_items: list[tuple[str, str]] = []
        skipped_404 = 0
        for raw_idx, rpath, rurl, nf_msg in dl_results:
            if rpath is None:
                skipped_404 += 1
                print(f"     [Bỏ qua ảnh 404 #{raw_idx + 1}] {nf_msg}")
                continue
            valid_raw_items.append((rpath, rurl))

        if not valid_raw_items:
            raise RuntimeError(f"Toàn bộ {len(img_urls)} ảnh của chương đều trả về 404 Not Found.")
        if len(img_urls) > 2 and skipped_404 > len(img_urls) * 0.4:
            raise RuntimeError(
                f"Quá nhiều ảnh lỗi 404 ({skipped_404}/{len(img_urls)} ảnh) - từ chối xuất bản chương lỗi."
            )

        if CLEAN_INPAGE_WATERMARKS:
            valid_raw_items, inpage_wm_logs = clean_chapter_images(valid_raw_items, chapter_url=chap_url)
            if inpage_wm_logs:
                print(f"     [Làm sạch watermark & banner] {len(inpage_wm_logs)} mục ({', '.join(inpage_wm_logs[:6])})")

        branded_paths, removed_wm_logs = apply_chapter_branding(
            valid_raw_items,
            work_dir=work_dir,
            comic_title=comic_title,
            chapter_num=chap_num,
            strip_source_wm=STRIP_SOURCE_WATERMARKS,
            add_own_banners=BRAND_ENABLE_BANNERS,
        )
        for wm_msg in removed_wm_logs:
            print(f"     [Xóa ảnh bản quyền web gốc] {wm_msg}")
        valid_raw_paths = branded_paths

        prepared_pages = pack_and_compress_chapter_images(
            valid_raw_paths,
            avif_dir,
            max_width=AVIF_MAX_WIDTH,
            quality=AVIF_QUALITY,
            effort=AVIF_EFFORT,
            target_height=SLICE_TARGET_HEIGHT,
            max_height=SLICE_MAX_HEIGHT,
        )
        shutil.rmtree(raw_dir, ignore_errors=True)

        tg_items = [
            (page["path"], f"{comic_title} - Ch.{chap_num:g} - P.{idx + 1}")
            for idx, page in enumerate(prepared_pages)
        ]
        tg_file_ids = upload_batch_to_telegram(tg_items, TG_BOT_TOKEN, TG_CHANNEL_ID, chunk_size=10)

        if len(tg_file_ids) != len(prepared_pages) or any(not fid for fid in tg_file_ids):
            raise RuntimeError(
                f"Upload Telegram thiếu file_id ({len(tg_file_ids)}/{len(prepared_pages)})."
            )

        has_gh = bool(GH_IMAGE_BACKUP and GH_BACKUP_REPO and GH_TOKEN)
        pages_compact = [
            [
                tg_file_ids[idx],
                f"chapters/{comic_slug}/ch-{chap_num:g}/{idx:03d}.avif" if has_gh else "",
                int(page["width"]),
                int(page["height"]),
                "avif",
            ]
            for idx, page in enumerate(prepared_pages)
        ]
        import json as _json
        pages_json_str = _json.dumps(pages_compact, separators=(",", ":"), ensure_ascii=False)

        job_row = db_exec(db_state, "SELECT chapter_title FROM sync_jobs WHERE id = ? LIMIT 1", [job_id]).rows
        chap_title = str(job_row[0][0] or "").strip() if job_row and job_row[0][0] else f"Chapter {chap_num:g}"

        upsert_res = db_exec(
            db_state,
            "INSERT INTO chapters (comic_id, chapter_number, title, pages_json, created_at) VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP) "
            "ON CONFLICT(comic_id, chapter_number) DO UPDATE SET title = excluded.title, pages_json = excluded.pages_json, created_at = CURRENT_TIMESTAMP RETURNING id",
            [comic_id, chap_num, chap_title, pages_json_str],
        )
        chapter_id = int(upsert_res.rows[0][0])

        batch_stmts: list[tuple[str, list]] = [
            ("DELETE FROM chapter_pages WHERE chapter_id = ?", [chapter_id]),
        ]
        gh_chunk: list[tuple[str, str]] = []
        for idx, page in enumerate(prepared_pages):
            clean_repo_path = f"chapters/{comic_slug}/ch-{chap_num:g}/{idx:03d}.avif" if has_gh else ""
            if has_gh:
                gh_chunk.append((page["path"], clean_repo_path))
            batch_stmts.append(
                (
                    "INSERT INTO chapter_pages (chapter_id, page_index, tg_file_id, gh_fallback_path, width, height, format) VALUES (?, ?, ?, ?, ?, ?, 'avif')",
                    [
                        chapter_id,
                        idx,
                        tg_file_ids[idx],
                        clean_repo_path,
                        page["width"],
                        page["height"],
                    ],
                )
            )
        if pages_compact:
            first_tg, first_gh = pages_compact[0][0], pages_compact[0][1]
            batch_stmts.append(
                (
                    "UPDATE comics SET updated_at = CURRENT_TIMESTAMP, "
                    "cover_file_id = CASE WHEN COALESCE(cover_file_id, '') = '' THEN ? ELSE cover_file_id END, "
                    "cover_gh_path = CASE WHEN COALESCE(cover_gh_path, '') = '' THEN ? ELSE cover_gh_path END "
                    "WHERE id = ?",
                    [first_tg, first_gh, comic_id],
                )
            )
        else:
            batch_stmts.append(("UPDATE comics SET updated_at = CURRENT_TIMESTAMP WHERE id = ?", [comic_id]))
        batch_stmts.append(("UPDATE sync_jobs SET status = 'published' WHERE id = ?", [job_id]))
        db_batch(db_state, batch_stmts)

        with _STATE_LOCK:
            published_by_comic[comic_title].append(chap_num)
            if gh_chunk:
                pending_gh_files.extend(gh_chunk)
                keep_work_dir = True

        elapsed = time.time() - t0
        skip_note = f" (bỏ qua {skipped_404} ảnh 404)" if skipped_404 else ""
        print(
            f"  [OK] {comic_slug} Ch.{chap_num:g} ({len(valid_raw_paths)} ảnh gốc -> {len(prepared_pages)} trang AVIF trong {elapsed:.1f}s){skip_note}"
        )
    except SourceBlockedError as b_err:
        tripped = breaker.record_block(chap_origin, str(b_err))
        if tripped:
            print(f"  [CIRCUIT BREAKER] Đã tạm ngắt tên miền {chap_origin} do bị chặn liên tiếp: {b_err}")
        db_exec(db_state, "UPDATE sync_jobs SET status = 'pending', error_log = ? WHERE id = ?", [str(b_err)[:500], job_id])
    except Exception as err:
        if chapter_id is not None:
            db_batch(
                db_state,
                [
                    ("DELETE FROM chapter_pages WHERE chapter_id = ?", [chapter_id]),
                    ("DELETE FROM chapters WHERE id = ?", [chapter_id]),
                ],
            )
        db_exec(
            db_state,
            "UPDATE sync_jobs SET status = 'pending', retry_count = retry_count + 1, error_log = ? WHERE id = ?",
            [str(err)[:500], job_id],
        )
        print(f"  [Lỗi job {job_id} - Ch.{chap_num:g}] {err}")
    finally:
        if not keep_work_dir and os.path.exists(work_dir):
            shutil.rmtree(work_dir, ignore_errors=True)


def is_chapter_url(url: str) -> bool:
    low = url.lower()
    return any(k in low for k in ("/chap-", "/chuong-", "/chapter-", "/oneshot"))


def publish_to_web(total_shards: int = 1):
    """Đồng bộ dữ liệu đã cào lên Web (D1 hoặc GitHub Edge Catalog)."""
    import subprocess
    if (
        os.getenv("ENABLE_D1_SYNC", "0").strip() == "1"
        and os.getenv("CF_ACCOUNT_ID", "").strip()
        and os.getenv("CF_API_TOKEN", "").strip()
    ):
        try:
            sync_script = os.path.join(_PROJECT_ROOT, "scripts", "sync_sqlite_to_d1.py")
            if os.path.exists(sync_script):
                print("[D1 Delta-Sync] Đang đồng bộ thay đổi mới nhất lên Cloudflare D1...")
                subprocess.run([sys.executable, sync_script], cwd=_PROJECT_ROOT, check=False)
        except Exception as sync_err:
            print(f"[Cảnh báo D1 Delta-Sync] {sync_err}")
    elif GH_BACKUP_REPO and GH_TOKEN:
        try:
            edge_script = os.path.join(_PROJECT_ROOT, "scripts", "backup_d1_and_sqlite.py")
            if os.path.exists(edge_script):
                print("[GitHub Edge Publish] Đang cập nhật Edge Catalog JSON (0 D1 quota)...")
                cmd = [sys.executable, edge_script, "--source", "sqlite", "--best-effort"]
                if total_shards > 1:
                    cmd.append("--merge-remote")
                subprocess.run(cmd, cwd=_PROJECT_ROOT, check=False)
        except Exception as edge_err:
            print(f"[Cảnh báo GitHub Edge] {edge_err}")


def run_sync(
    single_comic_url: str = "",
    mode: str = "auto",
    max_chapters: int = BATCH_LIMIT,
    max_comics: int = MAX_COMICS_LIMIT,
    shard_id: int = 1,
    total_shards: int = 1,
    defer_web_update: bool | None = None,
):
    if defer_web_update is None:
        defer_web_update = os.getenv("CRAWLER_DEFER_WEB_UPDATE", "1").strip() == "1"
    run_t0 = time.monotonic()
    db_state = {"client": get_db()}
    breaker = HostCircuitBreaker(threshold=3)
    stop_event = threading.Event()

    new_comics_log: list[str] = []
    published_by_comic: dict[str, list[float]] = defaultdict(list)
    target_slugs: list[str] = []
    comic_cache: dict[str, tuple[int, str]] = {}
    pending_gh_files: list[tuple[str, str]] = []
    adapters: dict[str, StandardHtmlRssAdapter] = {}
    watchlist_checked_count = 0
    completed_chapters_count = 0
    BACKUP_EVERY_N_CHAPTERS = int(os.getenv("BACKUP_EVERY_N_CHAPTERS", "200"))
    healed_count = 0
    processed_comics_set: set[str] = set()

    if single_comic_url:
        mode = "single-url"

    def get_adapter(origin: str, feed_url: str) -> StandardHtmlRssAdapter:
        if origin not in adapters:
            adapters[origin] = StandardHtmlRssAdapter(origin, feed_url, delay_seconds=0.0)
        return adapters[origin]

    def _parse_comic_url_target(comic_url: str) -> tuple[str, str, float | None]:
        specific_chap_url = ""
        specific_chap_num = None
        target_scan_url = comic_url
        if is_chapter_url(comic_url):
            specific_chap_url = comic_url
            match_c = re.search(r"(?:chap(?:ter)?|chương|c)[-_]?(\d+(?:\.\d+)?)", comic_url, re.IGNORECASE)
            if match_c:
                specific_chap_num = float(match_c.group(1))
            else:
                specific_chap_num = 1.0
            parsed_u = urlparse(comic_url)
            parts = parsed_u.path.rstrip("/").split("/")
            if len(parts) > 1 and any(k in parts[-1].lower() for k in ("chap", "chuong", "chapter", "oneshot")):
                parent_path = "/".join(parts[:-1])
                target_scan_url = f"{parsed_u.scheme}://{parsed_u.netloc}{parent_path}"
        return target_scan_url, specific_chap_url, specific_chap_num

    def _prefetch_comic_detail(base_url: str, feed_url: str, comic_url: str):
        if breaker.is_open(comic_url):
            return None, "circuit_open"
        target_scan_url, _, _ = _parse_comic_url_target(comic_url)
        adapter = get_adapter(base_url, feed_url)
        try:
            detail = adapter.fetch_comic_metadata(target_scan_url)
            breaker.record_success(target_scan_url)
            return detail, None
        except SourceBlockedError as b_err:
            tripped = breaker.record_block(comic_url, str(b_err))
            if tripped:
                print(f"[CIRCUIT BREAKER] Ngắt nguồn {urlparse(comic_url).netloc}: {b_err}")
            return None, b_err
        except Exception as e:
            return None, e

    def scan_comic_url(src_id: int, base_url: str, feed_url: str, comic_url: str, watchlist_id: int | None = None, prefetched_detail=None, prefetch_err=None):
        if breaker.is_open(comic_url):
            print(f"[Bỏ qua - Circuit Open] {comic_url}")
            return
        if (time.monotonic() - run_t0) >= MAX_RUNTIME_SECONDS * 0.6:
            return

        target_scan_url, specific_chap_url, specific_chap_num = _parse_comic_url_target(comic_url)
        adapter = get_adapter(base_url, feed_url)
        try:
            if prefetch_err is not None:
                if prefetch_err == "circuit_open":
                    return
                raise prefetch_err
            if prefetched_detail is not None:
                detail = prefetched_detail
            else:
                print(f"[Đang quét] {target_scan_url} (gốc: {comic_url})")
                detail = adapter.fetch_comic_metadata(target_scan_url)
                breaker.record_success(target_scan_url)

            if SKIP_CHAPTER_THRESHOLD > 0 and len(detail.chapters) > SKIP_CHAPTER_THRESHOLD:
                print(f"[Bỏ qua] Truyện '{detail.title}' có {len(detail.chapters)} chương (> ngưỡng {SKIP_CHAPTER_THRESHOLD} chap). Bỏ qua theo cấu hình.")
                return

            comic_id, slug, is_new = ensure_comic_exists(db_state, detail, target_scan_url)
            with _STATE_LOCK:
                comic_cache[slug] = (comic_id, detail.title)
                if slug not in target_slugs:
                    target_slugs.append(slug)
                if is_new:
                    new_comics_log.append(detail.title)
            if is_new:
                print(f"[Tạo truyện mới] {detail.title} ({len(detail.chapters)} chương)")

            if specific_chap_num is not None:
                print(f"[Ép cào lại] Xóa dữ liệu cũ của chương {specific_chap_num:g} để cào mới...")
                db_exec(
                    db_state,
                    "DELETE FROM chapters WHERE comic_id = ? AND chapter_number = ?",
                    [comic_id, specific_chap_num],
                )

            existing_nums = {
                float(r[0])
                for r in db_exec(db_state, "SELECT chapter_number FROM chapters WHERE comic_id = ?", [comic_id]).rows
            }
            job_stmts: list[tuple[str, list]] = []
            for ch in detail.chapters:
                should_add = ch.chapter_number not in existing_nums or (specific_chap_num is not None and abs(ch.chapter_number - specific_chap_num) < 1e-4)
                if should_add:
                    job_stmts.append(
                        (
                            "INSERT INTO sync_jobs (source_id, comic_slug, chapter_number, source_chapter_url, chapter_title, status) VALUES (?, ?, ?, ?, ?, 'pending') ON CONFLICT(source_chapter_url) DO UPDATE SET status = 'pending', retry_count = 0, error_log = '', chapter_title = excluded.chapter_title",
                            [src_id, slug, ch.chapter_number, ch.url, ch.title],
                        )
                    )
            if job_stmts:
                db_batch(db_state, job_stmts)
            print(f"[Hàng đợi] Đã thêm {len(job_stmts)} chương mới của '{detail.title}' vào sync_jobs.")

            latest_chap = max((ch.chapter_number for ch in detail.chapters), default=0.0)
            upsert_watchlist(
                db_state,
                comic_id=comic_id,
                source_id=src_id,
                source_comic_url=comic_url,
                latest_chap=latest_chap,
                comic_status=detail.status,
                found_new_chapters=bool(job_stmts),
            )
        except SourceBlockedError as b_err:
            tripped = breaker.record_block(comic_url, str(b_err))
            if tripped:
                print(f"[CIRCUIT BREAKER] Ngắt nguồn {urlparse(comic_url).netloc}: {b_err}")
            if watchlist_id is not None:
                mark_watchlist_error(db_state, watchlist_id)
        except Exception as e:
            print(f"[Lỗi quét truyện] {comic_url}: {e}")
            if watchlist_id is not None:
                mark_watchlist_error(db_state, watchlist_id)

    try:
        ensure_watchlist_schema(db_state)
        refresh_source_domains(db_state)
        print(f"[VinaReader Sync v2] Mode={mode} | MaxChapters={max_chapters} | TimeBudget={MAX_RUNTIME_SECONDS}s")

        # 1. Tự cứu các job lỗi cũ
        if mode in ("auto", "deep-sweep", "check-updates", "oldest-discovery"):
            healed_count = heal_stale_failed_jobs(db_state, force_all=(mode == "deep-sweep"))
            if healed_count > 0:
                print(f"[Auto-Healing] Đã hồi sinh {healed_count} chương lỗi cũ để thử lại.")

        # 2. Quét theo chế độ (Nếu là process-jobs, bỏ qua bước tìm kiếm/discovery, nhảy thẳng vào cào chap)
        if mode == "process-jobs":
            print("[Process Jobs Mode] Bỏ qua tìm kiếm, tiến hành cào thẳng hàng đợi sync_jobs...")
        elif mode == "backfill-genres":
            bf_rows = db_exec(
                db_state,
                """
                SELECT w.comic_id, w.source_comic_url, s.base_url, s.feed_url, c.title,
                       c.author_id, c.translator_id, COALESCE(c.doujinshi, ''), COALESCE(c.characters, '')
                FROM comic_watchlists w
                JOIN sync_sources s ON w.source_id = s.id
                JOIN comics c ON c.id = w.comic_id
                WHERE NOT EXISTS (SELECT 1 FROM comic_genres cg WHERE cg.comic_id = w.comic_id)
                   OR c.author_id IS NULL
                   OR c.translator_id IS NULL
                   OR COALESCE(c.doujinshi, '') = ''
                   OR COALESCE(c.characters, '') = ''
                ORDER BY c.id ASC
                """,
            ).rows
            print(f"[Backfill Metadata] Tìm thấy {len(bf_rows)} bộ truyện thiếu thông tin (Tác giả / Dịch giả / Doujinshi / Nhân vật / Thể loại)...")
            updated_cnt = 0

            def _fetch_bf(row):
                cid, c_url, b_url, f_url, c_title = int(row[0]), str(row[1]), str(row[2]), str(row[3]), str(row[4])
                adapter = get_adapter(b_url, f_url)
                return row, adapter.fetch_comic_metadata(c_url)

            with ThreadPoolExecutor(max_workers=16) as bf_pool:
                futures = [bf_pool.submit(_fetch_bf, r) for r in bf_rows]
                for fut in as_completed(futures):
                    try:
                        row, detail = fut.result()
                        cid, c_title = int(row[0]), str(row[4])
                        old_author_id, old_trans_id = row[5], row[6]
                        old_douj, old_chars = str(row[7] or ""), str(row[8] or "")

                        updates: list[str] = []
                        params: list[Any] = []
                        author_name = (getattr(detail, "author", "") or "").strip()
                        trans_name = (getattr(detail, "translator", "") or "").strip()
                        douj_val = (getattr(detail, "doujinshi", "") or "").strip()
                        chars_val = (getattr(detail, "characters", "") or "").strip()

                        if not old_author_id and author_name:
                            aid = sync_author(db_state, author_name)
                            if aid is not None:
                                updates.append("author_id = ?")
                                params.append(aid)
                        if not old_trans_id and trans_name:
                            tid = sync_translator(db_state, trans_name)
                            if tid is not None:
                                updates.append("translator_id = ?")
                                params.append(tid)
                            updates.append("translator = ?")
                            params.append(trans_name)
                        if not old_douj and douj_val:
                            updates.append("doujinshi = ?")
                            params.append(douj_val)
                        if not old_chars and chars_val:
                            updates.append("characters = ?")
                            params.append(chars_val)

                        changed = False
                        if updates:
                            params.append(cid)
                            db_exec(db_state, f"UPDATE comics SET {', '.join(updates)} WHERE id = ?", params)
                            changed = True
                        if detail.genres:
                            sync_comic_genres(db_state, cid, detail.genres)
                            changed = True
                        if changed:
                            updated_cnt += 1
                            print(f"  [OK] {c_title}")
                    except Exception as bf_err:
                        print(f"  [Lỗi] {bf_err}")
            print(f"[Backfill Metadata] Đã bổ sung thông tin cho {updated_cnt}/{len(bf_rows)} bộ truyện.")
            if updated_cnt > 0 and not defer_web_update:
                publish_to_web()
            return

        if mode == "process-jobs":
            print("[Process Jobs Mode] Sẵn sàng xử lý hàng đợi sync_jobs theo từng bộ truyện...")
        elif mode == "single-url":
            parsed = urlparse(single_comic_url)
            origin = f"{parsed.scheme}://{parsed.netloc}"
            sources = db_exec(
                db_state,
                "SELECT id, name, base_url, feed_url FROM sync_sources WHERE base_url LIKE ? LIMIT 1",
                [f"%{parsed.netloc}%"],
            ).rows
            if not sources:
                db_exec(
                    db_state,
                    "INSERT INTO sync_sources (name, base_url, feed_url, adapter_type, is_active) VALUES (?, ?, ?, 'standard', 0)",
                    [parsed.netloc, origin, single_comic_url],
                )
                sources = db_exec(
                    db_state,
                    "SELECT id, name, base_url, feed_url FROM sync_sources WHERE base_url LIKE ? LIMIT 1",
                    [f"%{parsed.netloc}%"],
                ).rows
            src_id, _, base_url, feed_url = int(sources[0][0]), str(sources[0][1]), str(sources[0][2]), str(sources[0][3])
            scan_comic_url(src_id, base_url, feed_url, single_comic_url)
        else:
            # 2A. Quét Smart Watchlist đến hạn (ưu tiên các bộ đã theo dõi, kể cả bộ từng cào lẻ!)
            if mode in ("deep-sweep", "check-updates"):
                wl_rows = db_exec(
                    db_state,
                    """
                    SELECT w.id, w.source_id, w.source_comic_url, s.base_url, s.feed_url
                    FROM comic_watchlists w
                    JOIN sync_sources s ON w.source_id = s.id
                    WHERE w.status = 'active'
                    ORDER BY w.priority DESC, COALESCE(w.last_checked_at, '') ASC, w.next_check_at ASC
                    LIMIT ?
                    """,
                    [WATCHLIST_SCAN_LIMIT * 3],
                ).rows
            else:
                wl_rows = db_exec(
                    db_state,
                    """
                    SELECT w.id, w.source_id, w.source_comic_url, s.base_url, s.feed_url
                    FROM comic_watchlists w
                    JOIN sync_sources s ON w.source_id = s.id
                    WHERE w.status = 'active' AND w.next_check_at <= CURRENT_TIMESTAMP
                    ORDER BY w.priority DESC, w.next_check_at ASC
                    LIMIT ?
                    """,
                    [WATCHLIST_SCAN_LIMIT],
                ).rows

            if wl_rows:
                print(f"[Smart Watchlist] Đang quét song song {len(wl_rows)} bộ truyện đến lịch kiểm tra ({SCAN_WORKERS} luồng)...")
                with ThreadPoolExecutor(max_workers=SCAN_WORKERS) as scan_pool:
                    wl_futs = [
                        scan_pool.submit(
                            scan_comic_url,
                            int(row[1]),
                            str(row[3]),
                            str(row[4]),
                            str(row[2]),
                            int(row[0]),
                        )
                        for row in wl_rows
                    ]
                    for fut in wl_futs:
                        try:
                            fut.result()
                            watchlist_checked_count += 1
                        except Exception as err:
                            print(f"[Lỗi luồng Watchlist] {err}")

            # 2B. Quét nguồn RSS / Trang chủ / Danh sách đa trang đang bật (nếu không phải watch-only)
            if mode in ("auto", "deep-sweep", "check-updates", "oldest-discovery") and mode != "process-jobs":
                pages_to_scan = max(DISCOVERY_PAGES, 10) if mode == "deep-sweep" else DISCOVERY_PAGES
                oldest_first = mode == "oldest-discovery"
                sources = db_exec(db_state, "SELECT id, name, base_url, feed_url FROM sync_sources WHERE is_active = 1").rows
                for src in sources:
                    src_id, _, base_url, feed_url = int(src[0]), str(src[1]), str(src[2]), str(src[3])
                    if breaker.is_open(base_url):
                        continue
                    adapter = get_adapter(base_url, feed_url)
                    try:
                        cursor_key = f"crawler_oldest_page_source_{src_id}"
                        cursor_row = db_exec(db_state, "SELECT value FROM site_settings WHERE key = ? LIMIT 1", [cursor_key]).rows
                        start_page = max(1, int(cursor_row[0][0] or 1)) if cursor_row else 1
                        
                        # Mỗi trang nguồn có ~40 truyện. Để lấy đủ max_comics, tính số trang cần quét:
                        pages_needed = max(1, (max_comics + 39) // 40) if oldest_first else 1
                        scan_pages = pages_needed if oldest_first else pages_to_scan

                        targets = [
                            i.url for i in adapter.fetch_catalog_pages(
                                max_pages=scan_pages,
                                oldest_first=oldest_first,
                                start_page=start_page,
                            )
                        ]
                        if oldest_first:
                            targets = targets[:max_comics]
                        breaker.record_success(base_url)
                        direction = "cũ → mới" if oldest_first else "mới → cũ"
                        page_note = f"từ trang {start_page} (quét {scan_pages} trang)" if oldest_first else f"{pages_to_scan} trang"
                        print(f"[Catalog Discovery | {direction}] Nguồn {feed_url}: thu được {len(targets)} truyện từ {page_note}.")
                    except SourceBlockedError as b_err:
                        breaker.record_block(base_url, str(b_err))
                        print(f"[Nguồn bị chặn] {feed_url}: {b_err}")
                        continue
                    except Exception as e:
                        print(f"[Lỗi đọc feed] {feed_url}: {e}")
                        continue

                    if targets:
                        if oldest_first:
                            # Fetch metadata concurrently across SCAN_WORKERS, then enqueue sequentially to preserve deterministic oldest-first order
                            print(f"[Catalog Discovery] Đang tải song song metadata {len(targets)} truyện ({SCAN_WORKERS} luồng) và xếp hàng cũ → mới...")
                            with ThreadPoolExecutor(max_workers=SCAN_WORKERS) as pre_pool:
                                prefetched = list(
                                    pre_pool.map(
                                        lambda u: _prefetch_comic_detail(base_url, feed_url, u),
                                        targets,
                                    )
                                )
                            for comic_url, (det, err) in zip(targets, prefetched):
                                scan_comic_url(
                                    src_id,
                                    base_url,
                                    feed_url,
                                    comic_url,
                                    prefetched_detail=det,
                                    prefetch_err=err,
                                )
                        else:
                            with ThreadPoolExecutor(max_workers=SCAN_WORKERS) as cat_pool:
                                cat_futs = [
                                    cat_pool.submit(scan_comic_url, src_id, base_url, feed_url, comic_url)
                                    for comic_url in targets
                                ]
                                for fut in cat_futs:
                                    try:
                                        fut.result()
                                    except Exception as err:
                                        print(f"[Lỗi luồng Catalog] {err}")

                    db_exec(db_state, "UPDATE sync_sources SET last_synced_at = CURRENT_TIMESTAMP WHERE id = ?", [src_id])
                    if oldest_first:
                        if targets:
                            pages_advanced = max(1, len(targets) // 40)
                            db_exec(
                                db_state,
                                "INSERT INTO site_settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = CURRENT_TIMESTAMP",
                                [cursor_key, str(start_page + scan_pages)],
                            )
                            print(f"[Oldest Cursor] Đã lưu trang tiếp theo: {start_page + scan_pages}.")
                        else:
                            db_exec(
                                db_state,
                                "INSERT INTO site_settings (key, value) VALUES (?, '1') ON CONFLICT(key) DO UPDATE SET value = '1', updated_at = CURRENT_TIMESTAMP",
                                [cursor_key],
                            )
                            print("[Oldest Cursor] Đã đến hết catalog nguồn; quay lại trang cũ nhất.")

            if mode == "oldest-discovery":
                print("[Oldest Discovery] Đã xếp sync_jobs theo thứ tự cũ → mới. Không cào chap trong workflow này.")
                return

        # 3. Vòng lặp xử lý liên tục từng bộ truyện một (cào xong toàn bộ chap của 1 truyện mới chuyển sang truyện khác)
        def _fetch_next_jobs_batch():
            if mode == "single-url":
                if not target_slugs:
                    return None
                db_exec(db_state, "UPDATE sync_jobs SET retry_count = 0 WHERE status = 'pending' AND comic_slug = ?", [target_slugs[0]])
                return db_exec(
                    db_state,
                    "SELECT j.id, j.source_id, j.comic_slug, j.chapter_number, j.source_chapter_url, s.base_url "
                    "FROM sync_jobs j JOIN sync_sources s ON j.source_id = s.id "
                    "WHERE j.status = 'pending' AND j.comic_slug = ? "
                    "ORDER BY j.chapter_number ASC, j.created_at ASC LIMIT ?",
                    [target_slugs[0], max_chapters],
                )

            filter_clause = "" if mode == "process-jobs" else "AND (s.is_active = 1 OR w.status = 'active')"
            cap_limit = SKIP_CHAPTER_THRESHOLD if SKIP_CHAPTER_THRESHOLD > 0 else MAX_PENDING_PER_COMIC
            if SKIP_CHAPTER_THRESHOLD > 0 and MAX_PENDING_PER_COMIC > 0:
                cap_limit = min(SKIP_CHAPTER_THRESHOLD, MAX_PENDING_PER_COMIC)
            elif SKIP_CHAPTER_THRESHOLD > 0:
                cap_limit = SKIP_CHAPTER_THRESHOLD
            having_clause = f"HAVING COUNT(*) <= {cap_limit}" if cap_limit > 0 else ""
            # Lấy danh sách toàn bộ các bộ pending, phân phối theo shard_id và total_shards bằng CRC32 deterministic
            all_pending_comics = db_exec(
                db_state,
                f"""
                SELECT j.comic_slug, COUNT(*) AS pending_cnt
                FROM sync_jobs j
                JOIN sync_sources s ON j.source_id = s.id
                LEFT JOIN comics c ON c.slug = j.comic_slug
                LEFT JOIN comic_watchlists w ON w.comic_id = c.id
                WHERE j.status = 'pending'
                  AND j.retry_count < 3
                  {filter_clause}
                GROUP BY j.comic_slug
                {having_clause}
                ORDER BY
                    MIN(j.created_at) ASC,
                    MIN(j.id) ASC
                """,
            ).rows

            if not all_pending_comics:
                return _LocalResult([], None, 0)

            with _STATE_LOCK:
                if len(processed_comics_set) >= max_comics:
                    print(f"[Shard {shard_id}/{total_shards}] Đã đạt số lượng truyện tối đa trong phiên ({max_comics} bộ). Dừng.")
                    return _LocalResult([], None, 0)

            # Lọc đúng bộ thuộc shard này và chưa cào trong phiên (dùng zlib.crc32 ổn định giữa mọi tiến trình)
            chosen_slug = ""
            for row in all_pending_comics:
                slug = str(row[0])
                if total_shards > 1 and (zlib.crc32(slug.encode("utf-8")) % total_shards) != (shard_id - 1):
                    continue
                with _STATE_LOCK:
                    if slug not in processed_comics_set:
                        processed_comics_set.add(slug)
                        chosen_slug = slug
                        break

            if not chosen_slug:
                return _LocalResult([], None, 0)

            print(f"[Shard {shard_id}/{total_shards} | Comic Queue ({len(processed_comics_set)}/{max_comics})] Tập trung cào toàn bộ chương của bộ '{chosen_slug}'...")
            return db_exec(
                db_state,
                """
                SELECT j.id, j.source_id, j.comic_slug, j.chapter_number, j.source_chapter_url, s.base_url
                FROM sync_jobs j
                JOIN sync_sources s ON j.source_id = s.id
                WHERE j.status = 'pending'
                  AND j.retry_count < 3
                  AND j.comic_slug = ?
                ORDER BY j.chapter_number ASC, j.created_at ASC
                LIMIT ?
                """,
                [chosen_slug, max_chapters],
            )

        def _flush_github_backup():
            nonlocal pending_gh_files
            with _STATE_LOCK:
                files_to_push = list(pending_gh_files)
                pending_gh_files = []
                cur_published = sum(len(chaps) for chaps in published_by_comic.values())
            if not files_to_push:
                return
            gh_t0 = time.time()
            print(f"[GitHub Backup] Đang đẩy {len(files_to_push)} trang vào 1 commit...")
            try:
                upload_batch_to_github_backup(
                    files_to_push,
                    GH_BACKUP_REPO,
                    GH_TOKEN,
                    commit_message=f"backup: batch {cur_published} chapters ({len(files_to_push)} pages)",
                )
                print(f"[GitHub Backup] Hoàn tất trong {time.time() - gh_t0:.1f}s.")
            except Exception as gh_err:
                print(f"[Cảnh báo GitHub Backup] Không thể đẩy backup lên GitHub (ảnh đã lưu thành công trên Telegram & Turso): {gh_err}")
            finally:
                for local_fp, _ in files_to_push:
                    wdir = os.path.dirname(os.path.dirname(local_fp))
                    if os.path.basename(wdir).startswith("job_") and os.path.exists(wdir):
                        shutil.rmtree(wdir, ignore_errors=True)

        stop_buffer = min(300.0, MAX_RUNTIME_SECONDS * 0.15)
        stop_deadline = run_t0 + max(30.0, MAX_RUNTIME_SECONDS - stop_buffer)
        last_periodic_backup_t = time.monotonic() + (shard_id * 17 % 90)
        cont_page_offset: dict[int, int] = defaultdict(int)
        batch_round = 0
        while not stop_event.is_set():
            if time.monotonic() >= stop_deadline:
                stop_event.set()
                break
            jobs_res = _fetch_next_jobs_batch()
            if jobs_res is None:
                if batch_round == 0:
                    print("[Dừng] Không lấy được danh sách chương từ URL đã nhập.")
                    return
                break
            if not jobs_res.rows:
                healed_mid = heal_stale_failed_jobs(db_state, force_all=False)
                if healed_mid > 0:
                    print(f"[Continuous Heal] Đã hồi sinh {healed_mid} chương lỗi để thử lại.")
                    jobs_res = _fetch_next_jobs_batch()
                if not jobs_res or not jobs_res.rows:
                    if CONTINUOUS_MODE and (stop_deadline - time.monotonic()) > 180.0 and mode == "process-jobs":
                        # Quét thêm danh mục nguồn (mỗi shard tự lọc phần thuộc shard mình) để chạy liên tục 6h không nghỉ
                        try:
                            sources = db_exec(db_state, "SELECT id, name, base_url, feed_url FROM sync_sources WHERE is_active = 1").rows
                            discovered_any = False
                            for src in sources:
                                src_id, _, base_url, feed_url = int(src[0]), str(src[1]), str(src[2]), str(src[3])
                                if breaker.is_open(base_url):
                                    continue
                                adapter = get_adapter(base_url, feed_url)
                                cursor_key = f"crawler_oldest_page_source_{src_id}"
                                cursor_row = db_exec(db_state, "SELECT value FROM site_settings WHERE key = ? LIMIT 1", [cursor_key]).rows
                                start_page = max(1, int(cursor_row[0][0] or 1)) if cursor_row else 1
                                scan_start = start_page + (shard_id - 1) * 2 + cont_page_offset[src_id]
                                cont_page_offset[src_id] += max(2, total_shards * 2)
                                targets = [
                                    i.url
                                    for i in adapter.fetch_catalog_pages(max_pages=2, oldest_first=True, start_page=scan_start)
                                ]
                                if targets:
                                    with ThreadPoolExecutor(max_workers=SCAN_WORKERS) as pre_pool:
                                        prefetched = list(pre_pool.map(lambda u: _prefetch_comic_detail(base_url, feed_url, u), targets))
                                    for comic_url, (det, err) in zip(targets, prefetched):
                                        if det and det.title:
                                            c_slug = normalize_vn_slug(det.title)
                                            if total_shards <= 1 or (zlib.crc32(c_slug.encode("utf-8")) % total_shards) == (shard_id - 1):
                                                scan_comic_url(src_id, base_url, feed_url, comic_url, prefetched_detail=det, prefetch_err=err)
                                                discovered_any = True
                            if discovered_any:
                                jobs_res = _fetch_next_jobs_batch()
                        except Exception as cont_err:
                            print(f"[Continuous Discovery Cảnh báo] {cont_err}")
                    if not jobs_res or not jobs_res.rows:
                        if batch_round == 0:
                            print("[Hoàn tất] Không còn chương nào đang chờ xử lý.")
                        break

            batch_round += 1
            print(
                f"[Đợt {batch_round} | Tăng tốc {CHAPTER_WORKERS}x{IMAGE_WORKERS} | Bots={len(parse_bot_tokens(TG_BOT_TOKEN))} | Trang {SLICE_TARGET_HEIGHT}px] "
                f"Bắt đầu xử lý {len(jobs_res.rows)} chương..."
            )
            with ThreadPoolExecutor(max_workers=CHAPTER_WORKERS) as chapter_pool:
                futs = [
                    chapter_pool.submit(
                        _process_job,
                        db_state,
                        job,
                        single_comic_url,
                        comic_cache,
                        published_by_comic,
                        pending_gh_files,
                        breaker,
                        stop_event,
                        run_t0,
                    )
                    for job in jobs_res.rows
                ]
                for fut in futs:
                    fut.result()

            if GH_IMAGE_BACKUP and len(pending_gh_files) >= 120:
                _flush_github_backup()

            # Nếu bộ truyện hiện tại đã cào xong hết chap pending, đẩy snapshot lên GitHub Edge Store theo chu kỳ an toàn
            cur_slug = str(jobs_res.rows[0][2])
            rem_for_comic = db_exec(
                db_state,
                "SELECT COUNT(*) FROM sync_jobs WHERE comic_slug = ? AND status = 'pending' AND retry_count < 3",
                [cur_slug],
            ).rows
            if not rem_for_comic or int(rem_for_comic[0][0]) == 0:
                if GH_IMAGE_BACKUP:
                    _flush_github_backup()
                batch_new_chaps = sum(len(chaps) for chaps in published_by_comic.values())
                completed_chapters_count += batch_new_chaps
                should_live_publish = (completed_chapters_count >= BACKUP_EVERY_N_CHAPTERS)
                if should_live_publish:
                    completed_chapters_count = 0

                if not defer_web_update and GH_BACKUP_REPO and GH_TOKEN and should_live_publish and os.getenv("ENABLE_LIVE_PUBLISH", "0").strip() == "1":
                    now_m = time.monotonic()
                    last_periodic_backup_t = now_m
                    try:
                        import subprocess
                        edge_script = os.path.join(_PROJECT_ROOT, "scripts", "backup_d1_and_sqlite.py")
                        if os.path.exists(edge_script):
                            print(f"[Live Publish | GitHub Edge] Bộ '{cur_slug}' đã hoàn tất -> cập nhật Edge Catalog (0 D1 reads/writes)...")
                            cmd = [sys.executable, edge_script, "--source", "sqlite", "--best-effort"]
                            if total_shards > 1:
                                cmd.append("--merge-remote")
                            subprocess.run(cmd, cwd=_PROJECT_ROOT, check=False)
                    except Exception as live_err:
                        print(f"[Cảnh báo Live Publish] {live_err}")
                if (
                    not defer_web_update
                    and os.getenv("ENABLE_D1_SYNC", "0").strip() == "1"
                    and os.getenv("CF_ACCOUNT_ID", "").strip()
                    and os.getenv("CF_API_TOKEN", "").strip()
                ):
                    try:
                        import subprocess
                        sync_script = os.path.join(_PROJECT_ROOT, "scripts", "sync_sqlite_to_d1.py")
                        if os.path.exists(sync_script):
                            print(f"[D1 Sync] Đồng bộ '{cur_slug}' lên D1...")
                            subprocess.run([sys.executable, sync_script, "--skip-backup"], cwd=_PROJECT_ROOT, check=False)
                    except Exception as live_err:
                        print(f"[Cảnh báo D1 Sync] {live_err}")

            if time.monotonic() >= stop_deadline:
                stop_event.set()
                break
            # Nếu toàn bộ nguồn đang bị Circuit Breaker ngắt hết, dừng vòng lặp tránh spin
            if breaker.tripped_hosts() and len(jobs_res.rows) > 0:
                rem_check = db_exec(db_state, "SELECT COUNT(*) FROM sync_jobs WHERE status = 'pending' AND retry_count < 3").rows
                if not rem_check or int(rem_check[0][0]) == 0:
                    break

        # 4. Đẩy nốt GitHub Backup còn lại
        _flush_github_backup()
        total_published = sum(len(chaps) for chaps in published_by_comic.values())

        # 5. Đếm hàng đợi còn tồn
        remain_res = db_exec(db_state, "SELECT COUNT(*) FROM sync_jobs WHERE status = 'pending' AND retry_count < 3")
        remaining_jobs = int(remain_res.rows[0][0]) if remain_res.rows else 0

        total_elapsed = time.monotonic() - run_t0
        print(
            f"[Tổng kết] Hoàn thành {total_published} chương trong {total_elapsed:.1f}s "
            f"(Watchlist kiểm tra: {watchlist_checked_count} | Tồn kho: {remaining_jobs})."
        )

        # 6. Gửi báo cáo Telegram dạng Dashboard nếu có cập nhật hoặc có cảnh báo Circuit Breaker
        tripped = breaker.tripped_hosts()
        shard_tag = f" | Shard {shard_id}/{total_shards}" if total_shards > 1 else ""
        if new_comics_log or total_published > 0 or tripped:
            lines = [f"<b>[VinaReader Sync v2 | {mode}{shard_tag}]</b> ({total_elapsed:.0f}s)"]
            if new_comics_log:
                lines.append(f"🆕 <b>Bộ mới ({len(new_comics_log)}):</b> " + ", ".join(new_comics_log[:8]))
            if total_published > 0:
                lines.append(f"📚 <b>Đã xuất bản ({total_published} chap):</b>")
                for title, chaps in list(published_by_comic.items())[:12]:
                    chaps_sorted = sorted(chaps)
                    if len(chaps_sorted) == 1:
                        rng = f"Ch.{chaps_sorted[0]:g}"
                    else:
                        rng = f"Ch.{chaps_sorted[0]:g} → {chaps_sorted[-1]:g}"
                    lines.append(f"  • {title}: <b>+{len(chaps_sorted)} chap</b> ({rng})")
            lines.append(f"🔎 Watchlist quét: <b>{watchlist_checked_count}</b> | Hàng đợi còn: <b>{remaining_jobs}</b>")
            if stop_event.is_set():
                lines.append("⏱️ <i>Đã dừng sớm an toàn theo Time-Budget, phần còn lại sẽ chạy tiếp phiên sau.</i>")
            if tripped:
                lines.append("🚨 <b>Cảnh báo nguồn bị chặn (Circuit Breaker):</b>")
                for host, reason in tripped.items():
                    lines.append(f"  • {host}: {reason}")
            send_admin_telegram("\n".join(lines))
    finally:
        if os.path.exists(TEMP_DIR):
            shutil.rmtree(TEMP_DIR, ignore_errors=True)
        try:
            db_state["client"].close()
        except Exception:
            pass

        if not defer_web_update:
            if (
                os.getenv("ENABLE_D1_SYNC", "0").strip() == "1"
                and os.getenv("CF_ACCOUNT_ID", "").strip()
                and os.getenv("CF_API_TOKEN", "").strip()
            ):
                publish_to_web(total_shards=total_shards)
            elif GH_BACKUP_REPO and GH_TOKEN and (total_shards <= 1 or published_by_comic or new_comics_log or mode == "oldest-discovery"):
                publish_to_web(total_shards=total_shards)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="VinaReader Smart Watchlist & Auto-Sync Crawler v2")
    parser.add_argument("--comic-url", type=str, default="", help="URL bộ truyện cần cào & thêm vào Watchlist")
    parser.add_argument(
        "--mode",
        type=str,
        default="auto",
        choices=["auto", "watch-only", "deep-sweep", "single-url", "backfill-genres", "process-jobs", "check-updates", "oldest-discovery"],
        help="Chế độ chạy crawler",
    )
    parser.add_argument("--max-chapters", type=int, default=BATCH_LIMIT, help="Số chương tối đa xử lý trong 1 phiên")
    parser.add_argument("--max-comics", type=int, default=MAX_COMICS_LIMIT, help="Số lượng truyện tối đa cào trong 1 lần chạy")
    parser.add_argument("--shard-id", type=int, default=int(os.getenv("CRAWLER_SHARD_ID", "1")), help="Shard ID hiện tại")
    parser.add_argument("--total-shards", type=int, default=int(os.getenv("CRAWLER_TOTAL_SHARDS", "1")), help="Tổng số shard song song")
    args = parser.parse_args()
    run_sync(
        single_comic_url=args.comic_url.strip(),
        mode=args.mode,
        max_chapters=max(1, args.max_chapters),
        max_comics=max(1, args.max_comics),
        shard_id=max(1, args.shard_id),
        total_shards=max(1, args.total_shards),
    )
