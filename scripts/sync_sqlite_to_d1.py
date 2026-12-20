import os
import sys
import json
import argparse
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
    payload: dict = {"sql": sql}
    if params is not None:
        payload["params"] = params
    resp = client.post(url, headers=headers, json=payload, timeout=60.0)
    data = resp.json()
    if not data.get("success"):
        raise RuntimeError(f"D1 API error: {data.get('errors')}")
    return data.get("result", [])


def ensure_local_sync_state(conn: sqlite3.Connection):
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS d1_sync_state (
            table_name TEXT PRIMARY KEY,
            last_id INTEGER DEFAULT 0,
            last_ts TEXT DEFAULT ''
        )
        """
    )
    conn.commit()


def get_sync_state(conn: sqlite3.Connection, table_name: str) -> tuple[int, str]:
    row = conn.execute(
        "SELECT last_id, last_ts FROM d1_sync_state WHERE table_name = ? LIMIT 1",
        (table_name,),
    ).fetchone()
    if not row:
        return 0, ""
    return int(row[0] or 0), str(row[1] or "")


def set_sync_state(conn: sqlite3.Connection, table_name: str, last_id: int, last_ts: str = ""):
    conn.execute(
        """
        INSERT INTO d1_sync_state (table_name, last_id, last_ts) VALUES (?, ?, ?)
        ON CONFLICT(table_name) DO UPDATE SET last_id = excluded.last_id, last_ts = excluded.last_ts
        """,
        (table_name, last_id, last_ts),
    )
    conn.commit()


def backfill_local_covers(conn: sqlite3.Connection):
    """Tự động điền cover_file_id từ trang đầu của chương đầu tiên nếu cover đang rỗng."""
    conn.execute(
        """
        UPDATE comics
        SET cover_file_id = COALESCE(
                (SELECT p.tg_file_id FROM chapter_pages p
                 JOIN chapters ch ON p.chapter_id = ch.id
                 WHERE ch.comic_id = comics.id
                 ORDER BY ch.chapter_number ASC, p.page_index ASC LIMIT 1),
                cover_file_id
            ),
            cover_gh_path = COALESCE(
                (SELECT p.gh_fallback_path FROM chapter_pages p
                 JOIN chapters ch ON p.chapter_id = ch.id
                 WHERE ch.comic_id = comics.id
                 ORDER BY ch.chapter_number ASC, p.page_index ASC LIMIT 1),
                cover_gh_path
            )
        WHERE COALESCE(cover_file_id, '') = ''
          AND EXISTS (
              SELECT 1 FROM chapter_pages p
              JOIN chapters ch ON p.chapter_id = ch.id
              WHERE ch.comic_id = comics.id AND COALESCE(p.tg_file_id, '') != ''
          )
        """
    )
    conn.commit()


def sync_slug_entities(
    conn: sqlite3.Connection,
    client: httpx.Client,
    table: str,
    columns: list[str],
    update_cols: list[str],
    full: bool = False,
):
    last_id, _ = (0, "") if full else get_sync_state(conn, table)
    rows = conn.execute(
        f"SELECT id, {', '.join(columns)} FROM {table} WHERE id > ? ORDER BY id ASC",
        (last_id,),
    ).fetchall()
    if not rows:
        print(f"  - {table}: 0 new rows (skip)")
        return 0

    max_id = max(int(r[0]) for r in rows)
    placeholders = "(" + ", ".join(["?"] * len(columns)) + ")"
    max_rows_per_query = max(1, 95 // len(columns))
    update_clause = ", ".join([f"{c} = excluded.{c}" for c in update_cols])
    synced = 0

    for i in range(0, len(rows), max_rows_per_query):
        sub = rows[i : i + max_rows_per_query]
        values_sql = ", ".join([placeholders] * len(sub))
        if table == "genres":
            sql = f"INSERT OR IGNORE INTO {table} ({', '.join(columns)}) VALUES {values_sql}"
        else:
            sql = (
                f"INSERT INTO {table} ({', '.join(columns)}) VALUES {values_sql} "
                f"ON CONFLICT(slug) DO UPDATE SET {update_clause}"
            )
        flat_params = []
        for r in sub:
            flat_params.extend(list(r[1:]))
        d1_query(client, sql, flat_params)
        synced += len(sub)

    set_sync_state(conn, table, max_id, "")
    print(f"  - {table}: {synced} delta rows synced")
    return synced


def sync_comics_delta(conn: sqlite3.Connection, client: httpx.Client, full: bool = False) -> list[str]:
    last_id, last_ts = (0, "") if full else get_sync_state(conn, "comics")
    rows = conn.execute(
        """
        SELECT c.id, c.slug, c.title, c.alt_titles, c.description,
               c.cover_file_id, c.cover_gh_path, c.status, c.is_featured, c.is_hidden,
               c.views_day, c.views_week, c.views_month, c.views_total,
               c.rating_avg, c.rating_count,
               a.slug AS author_slug, c.translator, t.slug AS translator_slug,
               c.doujinshi, c.characters, c.likes_count, c.updated_at
        FROM comics c
        LEFT JOIN authors a ON c.author_id = a.id
        LEFT JOIN translators t ON c.translator_id = t.id
        WHERE c.id > ? OR COALESCE(c.updated_at, '') > ?
        ORDER BY c.id ASC
        """,
        (last_id, last_ts),
    ).fetchall()

    if not rows:
        print("  - comics: 0 new/updated rows (skip)")
        return []

    max_id = max(last_id, max(int(r[0]) for r in rows))
    max_ts = max([last_ts] + [str(r[22] or "") for r in rows])
    synced_slugs: list[str] = [str(r[1]) for r in rows]

    # 22 bound parameters per row -> up to 4 rows per D1 HTTP query (88 params <= 100 limit)
    row_sql = (
        "("
        "?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, "
        "(SELECT id FROM authors WHERE slug = ? LIMIT 1), "
        "?, "
        "(SELECT id FROM translators WHERE slug = ? LIMIT 1), "
        "?, ?, ?, ?"
        ")"
    )
    cols = (
        "slug, title, alt_titles, description, cover_file_id, cover_gh_path, status, "
        "is_featured, is_hidden, views_day, views_week, views_month, views_total, "
        "rating_avg, rating_count, author_id, translator, translator_id, "
        "doujinshi, characters, likes_count, updated_at"
    )
    batch_size = 4
    synced = 0
    for i in range(0, len(rows), batch_size):
        sub = rows[i : i + batch_size]
        values_sql = ", ".join([row_sql] * len(sub))
        sql = (
            f"INSERT INTO comics ({cols}) VALUES {values_sql} "
            "ON CONFLICT(slug) DO UPDATE SET "
            "title = excluded.title, "
            "alt_titles = CASE WHEN excluded.alt_titles != '' THEN excluded.alt_titles ELSE comics.alt_titles END, "
            "description = CASE WHEN excluded.description != '' THEN excluded.description ELSE comics.description END, "
            "cover_file_id = CASE WHEN excluded.cover_file_id != '' THEN excluded.cover_file_id ELSE comics.cover_file_id END, "
            "cover_gh_path = CASE WHEN excluded.cover_gh_path != '' THEN excluded.cover_gh_path ELSE comics.cover_gh_path END, "
            "status = excluded.status, "
            "author_id = COALESCE(excluded.author_id, comics.author_id), "
            "translator = CASE WHEN excluded.translator != '' THEN excluded.translator ELSE comics.translator END, "
            "translator_id = COALESCE(excluded.translator_id, comics.translator_id), "
            "doujinshi = CASE WHEN excluded.doujinshi != '' THEN excluded.doujinshi ELSE comics.doujinshi END, "
            "characters = CASE WHEN excluded.characters != '' THEN excluded.characters ELSE comics.characters END, "
            "updated_at = excluded.updated_at"
        )
        flat_params = []
        for r in sub:
            flat_params.extend(list(r[1:]))
        d1_query(client, sql, flat_params)
        synced += len(sub)
        if synced % 100 == 0 or synced == len(rows):
            print(f"  - comics: {synced}/{len(rows)} delta synced", flush=True)

    set_sync_state(conn, "comics", max_id, max_ts)
    return synced_slugs


def sync_comic_genres_delta(conn: sqlite3.Connection, client: httpx.Client, comic_slugs: list[str], full: bool = False):
    if full:
        rows = conn.execute(
            """
            SELECT c.slug, g.slug
            FROM comic_genres cg
            JOIN comics c ON cg.comic_id = c.id
            JOIN genres g ON cg.genre_id = g.id
            """
        ).fetchall()
    elif comic_slugs:
        placeholders = ", ".join(["?"] * len(comic_slugs))
        rows = conn.execute(
            f"""
            SELECT c.slug, g.slug
            FROM comic_genres cg
            JOIN comics c ON cg.comic_id = c.id
            JOIN genres g ON cg.genre_id = g.id
            WHERE c.slug IN ({placeholders})
            """,
            comic_slugs,
        ).fetchall()
    else:
        rows = []

    if not rows:
        print("  - comic_genres: 0 delta rows (skip)")
        return 0

    pair_sql = "((SELECT id FROM comics WHERE slug = ? LIMIT 1), (SELECT id FROM genres WHERE slug = ? LIMIT 1))"
    synced = 0
    for i in range(0, len(rows), 45):
        sub = rows[i : i + 45]
        values_sql = ", ".join([pair_sql] * len(sub))
        sql = f"INSERT OR IGNORE INTO comic_genres (comic_id, genre_id) VALUES {values_sql}"
        flat_params = []
        for c_slug, g_slug in sub:
            flat_params.extend([c_slug, g_slug])
        d1_query(client, sql, flat_params)
        synced += len(sub)
    print(f"  - comic_genres: {synced} delta links synced")
    return synced


def sync_chapters_packed_delta(conn: sqlite3.Connection, client: httpx.Client, full: bool = False):
    """Đồng bộ chapters kèm mảng pages_json nén gọn -> 1 chương chỉ tốn 1 row write trên D1."""
    last_id, _ = (0, "") if full else get_sync_state(conn, "chapters")
    rows = conn.execute(
        """
        SELECT ch.id, c.slug, ch.chapter_number, ch.title, ch.views, ch.created_at
        FROM chapters ch
        JOIN comics c ON ch.comic_id = c.id
        WHERE ch.id > ?
        ORDER BY ch.id ASC
        """,
        (last_id,),
    ).fetchall()

    if not rows:
        print("  - chapters (packed pages_json): 0 new rows (skip)")
        return 0

    max_id = max(int(r[0]) for r in rows)
    packed_rows = []
    for ch_id, c_slug, chap_num, title, views, created_at in rows:
        pages = conn.execute(
            """
            SELECT tg_file_id, gh_fallback_path, width, height, format
            FROM chapter_pages
            WHERE chapter_id = ?
            ORDER BY page_index ASC
            """,
            (ch_id,),
        ).fetchall()
        pages_compact = [
            [str(p[0]), str(p[1] or ""), int(p[2] or 1080), int(p[3] or 1400), str(p[4] or "avif")]
            for p in pages
        ]
        pages_json = json.dumps(pages_compact, separators=(",", ":"), ensure_ascii=False)
        packed_rows.append((c_slug, chap_num, title or "", views or 0, pages_json, created_at))

    # 6 params per row -> up to 15 chapters per D1 query (90 params <= 100 limit)
    row_sql = "((SELECT id FROM comics WHERE slug = ? LIMIT 1), ?, ?, ?, ?, ?)"
    synced = 0
    for i in range(0, len(packed_rows), 15):
        sub = packed_rows[i : i + 15]
        values_sql = ", ".join([row_sql] * len(sub))
        sql = (
            "INSERT INTO chapters (comic_id, chapter_number, title, views, pages_json, created_at) "
            f"VALUES {values_sql} "
            "ON CONFLICT(comic_id, chapter_number) DO UPDATE SET "
            "title = excluded.title, "
            "pages_json = CASE WHEN excluded.pages_json != '[]' THEN excluded.pages_json ELSE chapters.pages_json END"
        )
        flat_params = []
        for item in sub:
            flat_params.extend(list(item))
        d1_query(client, sql, flat_params)
        synced += len(sub)
        if synced % 150 == 0 or synced == len(packed_rows):
            print(f"  - chapters (packed): {synced}/{len(packed_rows)} synced", flush=True)

    set_sync_state(conn, "chapters", max_id, "")
    return synced


def main():
    parser = argparse.ArgumentParser(description="Delta Sync Local SQLite (comic.db) -> Cloudflare D1")
    parser.add_argument("--full", action="store_true", help="Đồng bộ lại toàn bộ dữ liệu (bỏ qua watermark)")
    parser.add_argument("--skip-backup", action="store_true", help="Bỏ qua bước đẩy snapshot backup lên GitHub")
    args = parser.parse_args()

    if not CF_ACCOUNT_ID or not CF_API_TOKEN:
        print("ERROR: Missing CF_ACCOUNT_ID or CF_API_TOKEN in .env", file=sys.stderr)
        sys.exit(1)
    if not os.path.exists(DB_PATH):
        print(f"ERROR: Local SQLite DB not found at {DB_PATH}", file=sys.stderr)
        sys.exit(1)

    conn = sqlite3.connect(DB_PATH, timeout=30.0)
    ensure_local_sync_state(conn)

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

    backfill_local_covers(conn)

    print(f"Delta-Syncing {DB_PATH} -> Cloudflare D1 ({D1_DATABASE_ID}) [full={args.full}]...")
    with httpx.Client() as client:
        sync_slug_entities(conn, client, "authors", ["slug", "name"], ["name"], full=args.full)
        sync_slug_entities(conn, client, "translators", ["slug", "name"], ["name"], full=args.full)
        sync_slug_entities(
            conn,
            client,
            "genres",
            ["slug", "name", "description", "comic_count"],
            ["name", "description", "comic_count"],
            full=args.full,
        )
        changed_slugs = sync_comics_delta(conn, client, full=args.full)
        sync_comic_genres_delta(conn, client, changed_slugs, full=args.full)
        sync_chapters_packed_delta(conn, client, full=args.full)

    conn.close()
    print("Done Delta-Sync Local SQLite -> Cloudflare D1 (Zero chapter_pages writes!).")

    if not args.skip_backup and os.getenv("AUTO_GH_BACKUP", "1").strip() != "0":
        try:
            from backup_d1_and_sqlite import build_backup_files, fetch_all_from_sqlite, push_backup_to_github

            print("Running automatic GitHub DB backup snapshot (best-effort)...")
            snapshot = fetch_all_from_sqlite(DB_PATH)
            data_files, manifest_files = build_backup_files(snapshot)
            push_backup_to_github(data_files, manifest_files)
        except Exception as exc:
            print(f"[Warn] Automatic GitHub DB backup failed (non-fatal): {exc}")


if __name__ == "__main__":
    main()
