import os
import sys
import json
import sqlite3
import httpx
from dotenv import load_dotenv

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))

CF_ACCOUNT_ID = os.getenv("CF_ACCOUNT_ID", "").strip()
CF_API_TOKEN = os.getenv("CF_API_TOKEN", "").strip()
D1_DATABASE_ID = os.getenv("D1_DATABASE_ID", "8edbc99d-8149-40a4-bf8b-b9ef0e630a6f").strip()
DB_PATH = os.path.join(PROJECT_ROOT, "comic.db")


def d1_query(client: httpx.Client, sql: str, params: list | None = None):
    url = f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT_ID}/d1/database/{D1_DATABASE_ID}/query"
    headers = {
        "Authorization": f"Bearer {CF_API_TOKEN}",
        "Content-Type": "application/json",
    }
    payload = {"sql": sql}
    if params is not None:
        payload["params"] = params
    resp = client.post(url, headers=headers, json=payload, timeout=60.0)
    data = resp.json()
    if not data.get("success"):
        raise RuntimeError(f"D1 API error: {data.get('errors')}")
    return data.get("result", [])


def sync_table(
    conn: sqlite3.Connection,
    client: httpx.Client,
    table: str,
    columns: list[str],
    chunk_size: int = 50,
    mode: str = "INSERT OR REPLACE",
):
    cur = conn.cursor()
    cur.execute(f"SELECT {', '.join(columns)} FROM {table}")
    rows = cur.fetchall()
    if not rows:
        print(f"  - {table}: 0 rows (skip)")
        return 0

    total = len(rows)
    placeholders = "(" + ", ".join(["?"] * len(columns)) + ")"
    synced = 0
    for i in range(0, total, chunk_size):
        chunk = rows[i : i + chunk_size]
        # D1 parameter limit per query is 100 bound parameters; split if needed
        max_rows_per_query = max(1, 95 // len(columns))
        for j in range(0, len(chunk), max_rows_per_query):
            sub = chunk[j : j + max_rows_per_query]
            values_sql = ", ".join([placeholders] * len(sub))
            sql = f"{mode} INTO {table} ({', '.join(columns)}) VALUES {values_sql}"
            flat_params = []
            for row in sub:
                flat_params.extend(list(row))
            d1_query(client, sql, flat_params)
            synced += len(sub)
        print(f"  - {table}: {synced}/{total} synced", flush=True)
    return synced


def main():
    if not CF_ACCOUNT_ID or not CF_API_TOKEN:
        print("ERROR: Missing CF_ACCOUNT_ID or CF_API_TOKEN in .env", file=sys.stderr)
        sys.exit(1)
    if not os.path.exists(DB_PATH):
        print(f"ERROR: Local SQLite DB not found at {DB_PATH}", file=sys.stderr)
        sys.exit(1)

    conn = sqlite3.connect(DB_PATH)
    # Seed genres from vina_genres.json if genres table is empty
    genres_count = conn.execute("SELECT count(*) FROM genres").fetchone()[0]
    genres_file = os.path.join(PROJECT_ROOT, "scripts", "vina_genres.json")
    if genres_count == 0 and os.path.exists(genres_file):
        with open(genres_file, "r", encoding="utf-8") as f:
            genres_data = json.load(f)
        for g in genres_data:
            conn.execute(
                "INSERT OR IGNORE INTO genres (slug, name, description, comic_count) VALUES (?, ?, ?, ?)",
                (g["slug"], g["name"], g.get("description", ""), g.get("comic_count", 0)),
            )
        conn.commit()
        print(f"Seeded {len(genres_data)} genres into local comic.db")

    # Ensure default sync_source exists
    sources_count = conn.execute("SELECT count(*) FROM sync_sources").fetchone()[0]
    if sources_count == 0:
        conn.execute(
            "INSERT OR IGNORE INTO sync_sources (name, base_url, feed_url, adapter_type, is_active) VALUES (?, ?, ?, 'standard', 1)",
            ("VinaHentai Love", "https://vinahentai.love", "https://vinahentai.love/danh-sach"),
        )
        conn.commit()

    print(f"Syncing {DB_PATH} -> Cloudflare D1 ({D1_DATABASE_ID})...")
    with httpx.Client() as client:
        sync_table(conn, client, "authors", ["id", "slug", "name"])
        sync_table(conn, client, "translators", ["id", "slug", "name"])
        sync_table(conn, client, "genres", ["id", "slug", "name", "description", "comic_count"])
        sync_table(
            conn,
            client,
            "comics",
            [
                "id",
                "slug",
                "title",
                "alt_titles",
                "description",
                "cover_file_id",
                "cover_gh_path",
                "status",
                "is_featured",
                "is_hidden",
                "views_day",
                "views_week",
                "views_month",
                "views_total",
                "rating_avg",
                "rating_count",
                "author_id",
                "translator",
                "translator_id",
                "doujinshi",
                "characters",
                "likes_count",
                "updated_at",
            ],
        )
        sync_table(conn, client, "comic_genres", ["comic_id", "genre_id"])
        sync_table(conn, client, "chapters", ["id", "comic_id", "chapter_number", "title", "views", "created_at"])
        sync_table(
            conn,
            client,
            "chapter_pages",
            ["id", "chapter_id", "page_index", "tg_file_id", "gh_fallback_path", "width", "height", "format"],
        )
        sync_table(
            conn,
            client,
            "sync_sources",
            ["id", "name", "base_url", "feed_url", "adapter_type", "is_active", "last_synced_at"],
        )
    conn.close()
    print("Done syncing local SQLite -> Cloudflare D1!")


if __name__ == "__main__":
    main()
