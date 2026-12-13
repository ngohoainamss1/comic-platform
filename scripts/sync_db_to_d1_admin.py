"""Syncs current GitHub Edge snapshot catalog into Cloudflare D1 so Admin panel dashboard & list render instantly."""
from __future__ import annotations

import os
import sqlite3
import httpx
from dotenv import load_dotenv

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))
DB_PATH = os.path.join(PROJECT_ROOT, "comic.db")
CF_ACCOUNT_ID = os.getenv("CF_ACCOUNT_ID", "").strip()
CF_API_TOKEN = os.getenv("CF_API_TOKEN", "").strip()
D1_DATABASE_ID = os.getenv("D1_DATABASE_ID", "").strip()


def d1_query(client: httpx.Client, sql: str, params: list | None = None) -> list[dict]:
    url = f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT_ID}/d1/database/{D1_DATABASE_ID}/query"
    headers = {"Authorization": f"Bearer {CF_API_TOKEN}", "Content-Type": "application/json"}
    payload: dict = {"sql": sql}
    if params is not None:
        payload["params"] = params
    resp = client.post(url, headers=headers, json=payload, timeout=60.0)
    data = resp.json()
    if not data.get("success"):
        raise RuntimeError(f"D1 API error: {data.get('errors')} | SQL: {sql[:80]}")
    results = data.get("result", [])
    if results and isinstance(results, list):
        return results[0].get("results", []) or []
    return []


def main():
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(DB_PATH)
    if not (CF_ACCOUNT_ID and CF_API_TOKEN and D1_DATABASE_ID):
        raise RuntimeError("Missing CF credentials")

    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    try:
        authors = [dict(row) for row in conn.execute("SELECT * FROM authors")]
        translators = [dict(row) for row in conn.execute("SELECT * FROM translators")]
        genres = [dict(row) for row in conn.execute("SELECT * FROM genres")]
        comics = [dict(row) for row in conn.execute("SELECT * FROM comics")]
        comic_genres = [dict(row) for row in conn.execute("SELECT * FROM comic_genres")]
        chapters = [dict(row) for row in conn.execute("SELECT id, comic_id, chapter_number, title, views, pages_json, created_at FROM chapters")]
        sources = [dict(row) for row in conn.execute("SELECT * FROM sync_sources")]
    finally:
        conn.close()

    print(f"Syncing to D1: {len(comics)} comics, {len(chapters)} chapters, {len(genres)} genres...")
    with httpx.Client() as client:
        # Clear catalog on D1 first
        for tbl in ("chapter_pages", "chapters", "comic_genres", "comics", "authors", "translators", "genres", "sync_sources"):
            try:
                d1_query(client, f"DELETE FROM {tbl}")
            except Exception:
                pass

        for author in authors:
            d1_query(client, "INSERT OR REPLACE INTO authors (id, slug, name) VALUES (?, ?, ?)", [author["id"], author["slug"], author["name"]])
        for translator in translators:
            d1_query(client, "INSERT OR REPLACE INTO translators (id, slug, name) VALUES (?, ?, ?)", [translator["id"], translator["slug"], translator["name"]])

        for g in genres:
            d1_query(client, "INSERT OR REPLACE INTO genres (id, slug, name, description, comic_count) VALUES (?, ?, ?, ?, ?)", [g["id"], g["slug"], g["name"], g.get("description", ""), g.get("comic_count", 0)])

        for src in sources:
            d1_query(client, "INSERT OR REPLACE INTO sync_sources (id, name, base_url, feed_url, adapter_type, is_active, last_synced_at) VALUES (?, ?, ?, ?, ?, ?, ?)", [src["id"], src["name"], src["base_url"], src["feed_url"], src.get("adapter_type", "standard"), src.get("is_active", 1), src.get("last_synced_at")])

        for c in comics:
            d1_query(client, """
                INSERT OR REPLACE INTO comics (
                    id, slug, title, alt_titles, description, cover_file_id, cover_gh_path,
                    status, is_featured, is_hidden, views_day, views_week, views_month, views_total,
                    rating_avg, rating_count, author_id, translator, translator_id, doujinshi, characters, likes_count, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, [
                c["id"], c["slug"], c["title"], c.get("alt_titles", ""), c.get("description", ""),
                c.get("cover_file_id", ""), c.get("cover_gh_path", ""), c.get("status", "ongoing"),
                c.get("is_featured", 0), c.get("is_hidden", 0), c.get("views_day", 0), c.get("views_week", 0),
                c.get("views_month", 0), c.get("views_total", 0), c.get("rating_avg", 5.0), c.get("rating_count", 1),
                c.get("author_id"), c.get("translator", ""), c.get("translator_id"), c.get("doujinshi", ""),
                c.get("characters", ""), c.get("likes_count", 0), c.get("updated_at")
            ])

        for cg in comic_genres:
            d1_query(client, "INSERT OR IGNORE INTO comic_genres (comic_id, genre_id) VALUES (?, ?)", [cg["comic_id"], cg["genre_id"]])

        for ch in chapters:
            d1_query(client, "INSERT OR REPLACE INTO chapters (id, comic_id, chapter_number, title, pages_json, views, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)", [
                ch["id"], ch["comic_id"], ch["chapter_number"], ch.get("title", ""), ch.get("pages_json", "[]"), ch.get("views", 0), ch.get("created_at")
            ])

    print("D1 admin catalog sync completed successfully!")


if __name__ == "__main__":
    main()
