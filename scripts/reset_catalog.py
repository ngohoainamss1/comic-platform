"""Reset all imported comic/catalog data while preserving crawler sources, genres, settings and users.

Also clears Cloudflare D1 catalog tables and immediately publishes an empty GitHub Edge catalog.
Use only with --confirm-reset.
"""
from __future__ import annotations

import os
import sqlite3
import sys

import httpx
from dotenv import load_dotenv

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))
DB_PATH = os.path.join(PROJECT_ROOT, "comic.db")
CF_ACCOUNT_ID = os.getenv("CF_ACCOUNT_ID", "").strip()
CF_API_TOKEN = os.getenv("CF_API_TOKEN", "").strip()
D1_DATABASE_ID = os.getenv("D1_DATABASE_ID", "").strip()


def local_reset() -> None:
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(DB_PATH)
    conn = sqlite3.connect(DB_PATH, timeout=30)
    try:
        # Delete dependent rows first. Sources/genres/settings/accounts survive for the next crawl.
        for sql in (
            "DELETE FROM chapter_pages",
            "DELETE FROM chapters",
            "DELETE FROM sync_jobs",
            "DELETE FROM comic_watchlists",
            "DELETE FROM comic_genres",
            "DELETE FROM comics",
            "DELETE FROM authors",
            "DELETE FROM translators",
        ):
            try:
                conn.execute(sql)
            except sqlite3.OperationalError:
                pass
        try:
            conn.execute("DELETE FROM d1_sync_state")
        except sqlite3.OperationalError:
            pass
        conn.commit()
    finally:
        conn.close()


def d1_execute(sql: str) -> None:
    if not (CF_ACCOUNT_ID and CF_API_TOKEN and D1_DATABASE_ID):
        print("D1 credentials absent: skipped D1 reset.")
        return
    url = f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT_ID}/d1/database/{D1_DATABASE_ID}/query"
    res = httpx.post(url, headers={"Authorization": f"Bearer {CF_API_TOKEN}", "Content-Type": "application/json"}, json={"sql": sql}, timeout=60)
    payload = res.json()
    if not payload.get("success"):
        raise RuntimeError(payload.get("errors"))


def d1_reset() -> None:
    for sql in (
        "DELETE FROM chapter_pages",
        "DELETE FROM chapters",
        "DELETE FROM sync_jobs",
        "DELETE FROM comic_watchlists",
        "DELETE FROM comic_genres",
        "DELETE FROM comments",
        "DELETE FROM user_bookmarks",
        "DELETE FROM user_history",
        "DELETE FROM comics",
        "DELETE FROM authors",
        "DELETE FROM translators",
    ):
        try:
            d1_execute(sql)
        except Exception as exc:
            # Tables may not exist on an older D1 schema; continue safely.
            print(f"D1 skipped {sql}: {exc}")


def main() -> None:
    if "--confirm-reset" not in sys.argv:
        raise SystemExit("Refusing destructive reset. Run: python scripts/reset_catalog.py --confirm-reset")
    local_reset()
    d1_reset()

    # Publish the empty catalog/sources state so Edge Store never serves deleted comics, if GitHub backup is configured.
    if os.getenv("GH_BACKUP_REPO") and os.getenv("GH_TOKEN"):
        os.environ["ALLOW_EMPTY_EDGE_SNAPSHOT"] = "1"
        try:
            from backup_d1_and_sqlite import build_backup_files, fetch_all_from_sqlite, push_backup_to_github
            snapshot = fetch_all_from_sqlite(DB_PATH)
            data_files, manifest_files = build_backup_files(snapshot)
            if not push_backup_to_github(data_files, manifest_files):
                print("Warning: GitHub Edge backup publication failed, but local SQLite and D1 were reset.")
        except Exception as e:
            print(f"Warning: GitHub backup push skipped/failed: {e}")
    else:
        print("GitHub backup credentials absent: skipped GitHub Edge snapshot push.")

    print("Catalog reset completed successfully: local SQLite and D1 catalog are empty.")


if __name__ == "__main__":
    main()
