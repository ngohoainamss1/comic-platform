"""Backup & Disaster Recovery for Cloudflare D1 and Local SQLite (comic.db).

Exports catalog, genres, settings, spotlights, and packed chapter pages_json
to GH_BACKUP_REPO under `db-backup/` for:
  1. Zero-downtime Worker read fallback if Cloudflare D1 fails or hits quota.
  2. One-command full restore to local SQLite or a fresh Cloudflare D1 database.
"""

from __future__ import annotations

import time
import argparse
import base64
import gzip
import hashlib
import json
import os
import random
import shutil
import sqlite3
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import httpx
from dotenv import load_dotenv

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))

CF_ACCOUNT_ID = os.getenv("CF_ACCOUNT_ID", "").strip()
CF_API_TOKEN = os.getenv("CF_API_TOKEN", "").strip()
D1_DATABASE_ID = os.getenv("D1_DATABASE_ID", "8edbc99d-8149-40a4-bf8b-b9ef0e630a6f").strip()
GH_TOKEN = os.getenv("GH_TOKEN", "").strip()
GH_BACKUP_REPO = os.getenv("GH_BACKUP_REPO", "").strip()
DB_PATH = os.path.join(PROJECT_ROOT, "comic.db")


def git_blob_sha(content: bytes) -> str:
    header = f"blob {len(content)}\0".encode("utf-8")
    return hashlib.sha1(header + content).hexdigest()


def d1_query(client: httpx.Client, db_id: str, sql: str, params: list | None = None) -> list[dict]:
    url = f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT_ID}/d1/database/{db_id}/query"
    headers = {
        "Authorization": f"Bearer {CF_API_TOKEN}",
        "Content-Type": "application/json",
    }
    payload: dict = {"sql": sql}
    if params is not None:
        payload["params"] = params
    resp = client.post(url, headers=headers, json=payload, timeout=60.0)
    if resp.status_code >= 400:
        raise RuntimeError(f"D1 API {resp.status_code}: {resp.text[:300]} | SQL: {sql.strip().splitlines()[0]}")
    data = resp.json()
    if not data.get("success"):
        raise RuntimeError(f"D1 API error: {data.get('errors')}")
    results = data.get("result", [])
    if results and isinstance(results, list):
        return results[0].get("results", []) or []
    return []


def fetch_all_from_d1(db_id: str) -> dict:
    if not CF_ACCOUNT_ID or not CF_API_TOKEN:
        raise RuntimeError("Missing CF_ACCOUNT_ID or CF_API_TOKEN for D1 export")

    with httpx.Client() as client:
        genres = d1_query(client, db_id, "SELECT id, slug, name, description, comic_count FROM genres ORDER BY name ASC")
        authors = d1_query(client, db_id, "SELECT id, slug, name FROM authors ORDER BY id ASC")
        translators = d1_query(client, db_id, "SELECT id, slug, name FROM translators ORDER BY id ASC")
        comics = d1_query(
            client,
            db_id,
            """
            SELECT id, slug, title, alt_titles, description, cover_file_id, cover_gh_path,
                   status, author_id, translator_id, translator, doujinshi, characters,
                   is_featured, is_hidden, views_day, views_week, views_month, views_total,
                   likes_count, rating_avg, rating_count, updated_at
            FROM comics
            ORDER BY id ASC
            """,
        )
        comic_genres = d1_query(client, db_id, "SELECT comic_id, genre_id FROM comic_genres")
        chapters = d1_query(
            client,
            db_id,
            """
            SELECT id, comic_id, chapter_number, title, views, pages_json, created_at
            FROM chapters
            ORDER BY comic_id ASC, chapter_number ASC
            """,
        )
        try:
            site_settings = d1_query(client, db_id, "SELECT key, value FROM site_settings")
        except Exception:
            site_settings = []
        try:
            spotlights = d1_query(
                client,
                db_id,
                """
                SELECT id, code, platform, placement, title, subtitle, cta_text,
                       image_url, badge_text, priority, trigger_page, cooldown_hours, is_active
                FROM spotlight_campaigns
                ORDER BY priority DESC, id DESC
                """,
            )
        except Exception:
            spotlights = []

    return {
        "source": "d1",
        "genres": genres,
        "authors": authors,
        "translators": translators,
        "comics": comics,
        "comic_genres": comic_genres,
        "chapters": chapters,
        "site_settings": site_settings,
        "spotlight_campaigns": spotlights,
    }


def _rows_to_dicts(cursor: sqlite3.Cursor) -> list[dict]:
    cols = [d[0] for d in cursor.description]
    return [dict(zip(cols, row)) for row in cursor.fetchall()]


def fetch_all_from_sqlite(db_path: str) -> dict:
    if not os.path.exists(db_path):
        raise FileNotFoundError(f"SQLite DB not found: {db_path}")

    conn = sqlite3.connect(db_path, timeout=30.0)
    try:
        genres = _rows_to_dicts(conn.execute("SELECT id, slug, name, description, comic_count FROM genres ORDER BY name ASC"))
        authors = _rows_to_dicts(conn.execute("SELECT id, slug, name FROM authors ORDER BY id ASC"))
        translators = _rows_to_dicts(conn.execute("SELECT id, slug, name FROM translators ORDER BY id ASC"))
        comics = _rows_to_dicts(
            conn.execute(
                """
                SELECT id, slug, title, alt_titles, description, cover_file_id, cover_gh_path,
                       status, author_id, translator_id, translator, doujinshi, characters,
                       is_featured, is_hidden, views_day, views_week, views_month, views_total,
                       likes_count, rating_avg, rating_count, updated_at
                FROM comics
                ORDER BY id ASC
                """
            )
        )
        comic_genres = _rows_to_dicts(conn.execute("SELECT comic_id, genre_id FROM comic_genres"))
        chapter_cols = {row[1] for row in conn.execute("PRAGMA table_info(chapters)").fetchall()}
        pages_json_select = "COALESCE(pages_json, '[]') AS pages_json" if "pages_json" in chapter_cols else "'[]' AS pages_json"
        chapters = _rows_to_dicts(
            conn.execute(
                f"""
                SELECT id, comic_id, chapter_number, title, views,
                       {pages_json_select}, created_at
                FROM chapters
                ORDER BY comic_id ASC, chapter_number ASC
                """
            )
        )

        # Ensure pages_json is packed from chapter_pages if empty in SQLite
        for ch in chapters:
            raw_pj = str(ch.get("pages_json") or "").strip()
            if not raw_pj or raw_pj == "[]":
                pages = conn.execute(
                    """
                    SELECT tg_file_id, gh_fallback_path, width, height, format
                    FROM chapter_pages
                    WHERE chapter_id = ?
                    ORDER BY page_index ASC
                    """,
                    (ch["id"],),
                ).fetchall()
                packed = [
                    [str(p[0]), str(p[1] or ""), int(p[2] or 1080), int(p[3] or 1400), str(p[4] or "avif")]
                    for p in pages
                ]
                ch["pages_json"] = json.dumps(packed, separators=(",", ":"), ensure_ascii=False)

        try:
            site_settings = _rows_to_dicts(conn.execute("SELECT key, value FROM site_settings"))
        except Exception:
            site_settings = []
        try:
            spotlights = _rows_to_dicts(
                conn.execute(
                    """
                    SELECT id, code, platform, placement, title, subtitle, cta_text,
                           image_url, badge_text, priority, trigger_page, cooldown_hours, is_active
                    FROM spotlight_campaigns
                    ORDER BY priority DESC, id DESC
                    """
                )
            )
        except Exception:
            spotlights = []
        try:
            sync_sources = _rows_to_dicts(
                conn.execute("SELECT id, name, base_url, feed_url, adapter_type, is_active, last_synced_at FROM sync_sources ORDER BY id ASC")
            )
        except Exception:
            sync_sources = []
        try:
            sync_jobs = _rows_to_dicts(
                conn.execute(
                    """
                    SELECT s.name AS source_name, j.comic_slug, j.chapter_number,
                           j.source_chapter_url, j.chapter_title, j.status, j.retry_count,
                           j.error_log, j.created_at
                    FROM sync_jobs j
                    JOIN sync_sources s ON j.source_id = s.id
                    ORDER BY j.created_at ASC, j.id ASC
                    """
                )
            )
        except Exception:
            sync_jobs = []
        try:
            watchlists = _rows_to_dicts(
                conn.execute(
                    """
                    SELECT w.comic_id, c.slug AS comic_slug, s.name AS source_name, w.source_comic_url,
                           w.last_known_chapter, w.avg_release_hours, w.check_interval_mins,
                           w.priority, w.next_check_at, w.last_checked_at, w.last_new_chapter_at,
                           w.consecutive_errors, w.status
                    FROM comic_watchlists w
                    JOIN comics c ON w.comic_id = c.id
                    JOIN sync_sources s ON w.source_id = s.id
                    """
                )
            )
        except Exception:
            watchlists = []
    finally:
        conn.close()

    return {
        "source": "sqlite",
        "genres": genres,
        "authors": authors,
        "translators": translators,
        "comics": comics,
        "comic_genres": comic_genres,
        "chapters": chapters,
        "site_settings": site_settings,
        "spotlight_campaigns": spotlights,
        "sync_sources": sync_sources,
        "sync_jobs": sync_jobs,
        "comic_watchlists": watchlists,
    }


def _first_page_cover(chapters_for_comic: list[dict]) -> tuple[str, str]:
    for ch in sorted(chapters_for_comic, key=lambda x: float(x.get("chapter_number") or 0)):
        raw = str(ch.get("pages_json") or "")
        if not raw or raw == "[]":
            continue
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, list) and parsed and isinstance(parsed[0], list) and parsed[0][0]:
                return str(parsed[0][0]), str(parsed[0][1] or "")
        except Exception:
            pass
    return "", ""


def build_backup_files(snapshot: dict) -> tuple[dict[str, bytes], dict[str, bytes]]:
    """Returns (data_files_without_manifest, manifest_file_dict)."""
    authors_by_id = {int(a["id"]): a for a in snapshot["authors"]}
    translators_by_id = {int(t["id"]): t for t in snapshot["translators"]}
    genres_by_id = {int(g["id"]): g for g in snapshot["genres"]}

    chapters_by_comic: dict[int, list[dict]] = {}
    for ch in snapshot["chapters"]:
        cid = int(ch["comic_id"])
        chapters_by_comic.setdefault(cid, []).append(ch)

    genres_by_comic: dict[int, list[dict]] = {}
    genre_comic_counts: dict[int, int] = {}
    visible_comic_ids = {int(c["id"]) for c in snapshot["comics"] if int(c.get("is_hidden") or 0) == 0}

    for link in snapshot["comic_genres"]:
        cid = int(link["comic_id"])
        gid = int(link["genre_id"])
        if gid in genres_by_id:
            genres_by_comic.setdefault(cid, []).append(genres_by_id[gid])
            if cid in visible_comic_ids:
                genre_comic_counts[gid] = genre_comic_counts.get(gid, 0) + 1

    genres_out = []
    for g in snapshot["genres"]:
        gid = int(g["id"])
        genres_out.append(
            {
                "id": gid,
                "slug": str(g["slug"]),
                "name": str(g["name"]),
                "description": str(g.get("description") or ""),
                "comic_count": genre_comic_counts.get(gid, int(g.get("comic_count") or 0)),
            }
        )

    settings_map = {
        "site_name": "VinaReader",
        "announcement_enabled": "0",
        "announcement_text": "",
        "maintenance_mode": "0",
        "aff_smart_redirect_enabled": "1",
        "aff_cooldown_hours": "6",
        "aff_daily_cap": "2",
        "aff_trigger_chance": "40",
        "aff_default_target_url": "https://s.shopee.vn/9V3HvEQHP3",
    }
    public_keys = set(settings_map.keys())
    for row in snapshot.get("site_settings", []):
        k = str(row.get("key") or "")
        if k in public_keys:
            settings_map[k] = str(row.get("value") or "")

    active_spotlights = [
        {
            "id": int(s["id"]),
            "code": str(s.get("code") or ""),
            "platform": str(s.get("platform") or ""),
            "placement": str(s.get("placement") or ""),
            "title": str(s.get("title") or ""),
            "subtitle": str(s.get("subtitle") or ""),
            "cta_text": str(s.get("cta_text") or ""),
            "image_url": str(s.get("image_url") or ""),
            "badge_text": str(s.get("badge_text") or ""),
            "priority": int(s.get("priority") or 0),
            "trigger_page": int(s.get("trigger_page") or 0),
            "cooldown_hours": int(s.get("cooldown_hours") or 0),
        }
        for s in snapshot.get("spotlight_campaigns", [])
        if int(s.get("is_active") or 0) == 1
    ]

    data_files: dict[str, bytes] = {}
    data_files["db-backup/genres.json"] = json.dumps(genres_out, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    data_files["db-backup/settings.json"] = json.dumps(
        {"settings": settings_map, "spotlights": active_spotlights},
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")

    catalog_comics: list[dict] = []
    for c in snapshot["comics"]:
        if int(c.get("is_hidden") or 0) != 0:
            continue
        cid = int(c["id"])
        slug = str(c["slug"])
        c_chaps = sorted(
            chapters_by_comic.get(cid, []),
            key=lambda x: float(x.get("chapter_number") or 0),
            reverse=True,
        )
        cf = str(c.get("cover_file_id") or "")
        cg = str(c.get("cover_gh_path") or "")
        if not cf:
            cf, cg = _first_page_cover(c_chaps)

        author_obj = None
        if c.get("author_id") is not None and int(c["author_id"]) in authors_by_id:
            a = authors_by_id[int(c["author_id"])]
            author_obj = {"id": int(a["id"]), "slug": str(a["slug"]), "name": str(a["name"])}

        translator_obj = None
        if c.get("translator_id") is not None and int(c["translator_id"]) in translators_by_id:
            t = translators_by_id[int(c["translator_id"])]
            translator_obj = {"id": int(t["id"]), "slug": str(t["slug"]), "name": str(t["name"])}

        c_genres = sorted(
            [{"id": int(g["id"]), "slug": str(g["slug"]), "name": str(g["name"])} for g in genres_by_comic.get(cid, [])],
            key=lambda g: g["name"],
        )

        latest_chapters = [
            {
                "id": int(ch["id"]),
                "chapter_number": float(ch["chapter_number"]) if float(ch["chapter_number"]) % 1 != 0 else int(float(ch["chapter_number"])),
                "title": str(ch.get("title") or ""),
                "created_at": str(ch.get("created_at") or ""),
            }
            for ch in c_chaps[:2]
        ]

        catalog_entry = {
            "id": cid,
            "slug": slug,
            "title": str(c["title"]),
            "alt_titles": str(c.get("alt_titles") or ""),
            "description": str(c.get("description") or ""),
            "cover_file_id": cf,
            "cover_gh_path": cg,
            "status": str(c.get("status") or "ongoing"),
            "is_featured": int(c.get("is_featured") or 0),
            "views_day": int(c.get("views_day") or 0),
            "views_week": int(c.get("views_week") or 0),
            "views_month": int(c.get("views_month") or 0),
            "views_total": int(c.get("views_total") or 0),
            "likes_count": int(c.get("likes_count") or 0),
            "rating_avg": float(c.get("rating_avg") or 5.0),
            "rating_count": int(c.get("rating_count") or 1),
            "updated_at": str(c.get("updated_at") or ""),
            "translator": str(c.get("translator") or ""),
            "doujinshi": str(c.get("doujinshi") or ""),
            "characters": str(c.get("characters") or ""),
            "author": author_obj,
            "translator_obj": translator_obj,
            "genre_slugs": [g["slug"] for g in c_genres],
            "latest_chapter": latest_chapters[0]["chapter_number"] if latest_chapters else None,
            "latest_chapter_id": latest_chapters[0]["id"] if latest_chapters else None,
            "latest_chapters": latest_chapters,
        }
        catalog_comics.append(catalog_entry)

        detail_chapters = [
            {
                "id": int(ch["id"]),
                "chapter_number": float(ch["chapter_number"]) if float(ch["chapter_number"]) % 1 != 0 else int(float(ch["chapter_number"])),
                "title": str(ch.get("title") or ""),
                "views": int(ch.get("views") or 0),
                "created_at": str(ch.get("created_at") or ""),
            }
            for ch in c_chaps
        ]
        detail_payload = {
            **catalog_entry,
            "genres": c_genres,
            "chapters": detail_chapters,
        }
        data_files[f"db-backup/comics/{slug}.json"] = json.dumps(
            detail_payload, ensure_ascii=False, separators=(",", ":")
        ).encode("utf-8")

        for ch in c_chaps:
            ch_id = int(ch["id"])
            raw_pj = str(ch.get("pages_json") or "[]")
            try:
                pages_parsed = json.loads(raw_pj)
                if not isinstance(pages_parsed, list):
                    pages_parsed = []
            except Exception:
                pages_parsed = []
            ch_num = float(ch["chapter_number"])
            ch_payload = {
                "id": ch_id,
                "comic_id": cid,
                "comic_slug": slug,
                "comic_title": str(c["title"]),
                "chapter_number": ch_num if ch_num % 1 != 0 else int(ch_num),
                "title": str(ch.get("title") or ""),
                "pages_json": pages_parsed,
            }
            data_files[f"db-backup/chapters/{ch_id}.json"] = json.dumps(
                ch_payload, ensure_ascii=False, separators=(",", ":")
            ).encode("utf-8")

    data_files["db-backup/comics.json"] = json.dumps(
        catalog_comics, ensure_ascii=False, separators=(",", ":")
    ).encode("utf-8")

    # Gzipped full SQL-table JSON snapshot for disaster recovery
    full_json_bytes = json.dumps(snapshot, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    data_files["db-backup/full-snapshot.json.gz"] = gzip.compress(full_json_bytes, compresslevel=6, mtime=0)

    manifest = {
        "version": 1,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "source": snapshot.get("source", "unknown"),
        "counts": {
            "genres": len(genres_out),
            "authors": len(snapshot["authors"]),
            "translators": len(snapshot["translators"]),
            "comics": len(catalog_comics),
            "chapters": sum(len(v) for k, v in chapters_by_comic.items() if k in visible_comic_ids),
        },
    }
    manifest_files = {
        "db-backup/manifest.json": json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8")
    }
    return data_files, manifest_files


def push_backup_to_github(data_files: dict[str, bytes], manifest_files: dict[str, bytes]) -> bool:
    if not GH_BACKUP_REPO or not GH_TOKEN:
        print("SKIP GitHub backup: GH_BACKUP_REPO or GH_TOKEN not set.")
        return False

    headers = {
        "Authorization": f"Bearer {GH_TOKEN}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    base_api = f"https://api.github.com/repos/{GH_BACKUP_REPO}"

    with httpx.Client(timeout=60.0) as client:
        ref_res = client.get(f"{base_api}/git/ref/heads/main", headers=headers)
        if ref_res.status_code == 404:
            # Empty repo bootstrap via Contents API for manifest
            print("Bootstrapping main branch in GH_BACKUP_REPO...")
            m_path, m_bytes = next(iter(manifest_files.items()))
            put_res = client.put(
                f"{base_api}/contents/{m_path}",
                headers=headers,
                json={
                    "message": "chore: initialize db-backup",
                    "content": base64.b64encode(m_bytes).decode("utf-8"),
                    "branch": "main",
                },
            )
            put_res.raise_for_status()
            ref_res = client.get(f"{base_api}/git/ref/heads/main", headers=headers)
        ref_res.raise_for_status()
        latest_commit_sha = ref_res.json()["object"]["sha"]

        commit_res = client.get(f"{base_api}/git/commits/{latest_commit_sha}", headers=headers)
        commit_res.raise_for_status()
        base_tree_sha = commit_res.json()["tree"]["sha"]

        tree_get = client.get(f"{base_api}/git/trees/{base_tree_sha}?recursive=1", headers=headers)
        tree_get.raise_for_status()
        existing_blobs = {
            item["path"]: item["sha"]
            for item in tree_get.json().get("tree", [])
            if item.get("type") == "blob" and item.get("path", "").startswith("db-backup/")
        }

        # Safety lock: never let a failed/empty runner overwrite a populated Edge catalog.
        # A destructive reset must explicitly set ALLOW_EMPTY_EDGE_SNAPSHOT=1.
        incoming_catalog = data_files.get("db-backup/comics.json", b"[]")
        try:
            incoming_count = len(json.loads(incoming_catalog.decode("utf-8")))
        except Exception:
            incoming_count = -1
        if incoming_count == 0 and "db-backup/comics.json" in existing_blobs and os.getenv("ALLOW_EMPTY_EDGE_SNAPSHOT", "0") != "1":
            old_res = client.get(
                f"{base_api}/contents/db-backup/comics.json",
                headers={**headers, "Accept": "application/vnd.github.raw+json"},
            )
            if old_res.status_code == 200:
                try:
                    if len(json.loads(old_res.text)) > 0:
                        print("REFUSED: empty backup snapshot would overwrite a populated GitHub Edge catalog. Set ALLOW_EMPTY_EDGE_SNAPSHOT=1 only for a deliberate reset.")
                        return False
                except Exception:
                    pass

        # Check if any data file actually changed
        changed_data: dict[str, bytes] = {}
        for path, raw_bytes in data_files.items():
            local_sha = git_blob_sha(raw_bytes)
            if existing_blobs.get(path) != local_sha:
                changed_data[path] = raw_bytes

        deleted_paths = [
            p for p in existing_blobs.keys()
            if p not in data_files and p not in manifest_files
        ]

        if not changed_data and not deleted_paths:
            print("Backup snapshot unchanged on GitHub (0 diffs, skipped commit).")
            return True

        files_to_upload = {**changed_data, **manifest_files}
        print(
            f"Pushing DB backup to {GH_BACKUP_REPO}: {len(changed_data)} changed/new files, "
            f"{len(deleted_paths)} removed stale files..."
        )

        def _create_blob(item: tuple[str, bytes]) -> tuple[str, str] | None:
            p, raw = item
            b64 = base64.b64encode(raw).decode("utf-8")
            for attempt in range(1, 6):
                try:
                    time.sleep(0.1 * attempt)
                    res = client.post(
                        f"{base_api}/git/blobs",
                        headers=headers,
                        json={"content": b64, "encoding": "base64"},
                        timeout=45.0,
                    )
                    if res.status_code in (403, 429, 502, 503, 504):
                        time.sleep(1.5 * attempt)
                        continue
                    res.raise_for_status()
                    return p, res.json()["sha"]
                except Exception as e:
                    if attempt == 5:
                        print(f"[Cảnh báo Blob] Không thể tạo blob cho {p} sau 5 lần thử: {e}. Bỏ qua file này.")
                        return None
                    time.sleep(1.0 * attempt)
            return None

        tree_entries = []
        with ThreadPoolExecutor(max_workers=4) as pool:
            for res_item in pool.map(_create_blob, files_to_upload.items()):
                if res_item is not None:
                    p, blob_sha = res_item
                    tree_entries.append({"path": p, "mode": "100644", "type": "blob", "sha": blob_sha})

        for del_path in deleted_paths:
            tree_entries.append({"path": del_path, "mode": "100644", "type": "blob", "sha": None})

        tree_res = client.post(
            f"{base_api}/git/trees",
            headers=headers,
            json={"base_tree": base_tree_sha, "tree": tree_entries},
        )
        tree_res.raise_for_status()
        new_tree_sha = tree_res.json()["sha"]

        new_commit_res = client.post(
            f"{base_api}/git/commits",
            headers=headers,
            json={
                "message": f"backup: db snapshot ({len(changed_data)} updated, {len(deleted_paths)} pruned)",
                "tree": new_tree_sha,
                "parents": [latest_commit_sha],
            },
        )
        new_commit_res.raise_for_status()
        new_commit_sha = new_commit_res.json()["sha"]

        patch_res = client.patch(
            f"{base_api}/git/refs/heads/main",
            headers=headers,
            json={"sha": new_commit_sha},
        )
        if patch_res.status_code in (409, 422):
            raise RuntimeError(f"FAST_FORWARD_CONFLICT: {patch_res.status_code}")
        patch_res.raise_for_status()
        print(f"DB backup committed: {new_commit_sha[:10]}")
        return True


def download_snapshot_from_github() -> dict:
    if not GH_BACKUP_REPO or not GH_TOKEN:
        raise RuntimeError("Missing GH_BACKUP_REPO or GH_TOKEN")
    url = f"https://api.github.com/repos/{GH_BACKUP_REPO}/contents/db-backup/full-snapshot.json.gz"
    headers = {
        "Authorization": f"Bearer {GH_TOKEN}",
        "Accept": "application/vnd.github.raw+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    with httpx.Client(timeout=60.0) as client:
        res = client.get(url, headers=headers)
        res.raise_for_status()
        raw_json = gzip.decompress(res.content).decode("utf-8")
        return json.loads(raw_json)


def restore_to_sqlite(snapshot: dict, db_path: str):
    conn = sqlite3.connect(db_path, timeout=30.0)
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS site_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL DEFAULT '',
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()
        chapter_cols = {row[1] for row in conn.execute("PRAGMA table_info(chapters)").fetchall()}
        if "pages_json" not in chapter_cols:
            conn.execute("ALTER TABLE chapters ADD COLUMN pages_json TEXT DEFAULT '[]'")
        conn.commit()
        for a in snapshot.get("authors", []):
            conn.execute(
                "INSERT INTO authors (slug, name) VALUES (?, ?) ON CONFLICT(slug) DO UPDATE SET name = excluded.name",
                (a["slug"], a["name"]),
            )
        for t in snapshot.get("translators", []):
            conn.execute(
                "INSERT INTO translators (slug, name) VALUES (?, ?) ON CONFLICT(slug) DO UPDATE SET name = excluded.name",
                (t["slug"], t["name"]),
            )
        for g in snapshot.get("genres", []):
            conn.execute(
                """
                INSERT INTO genres (slug, name, description, comic_count) VALUES (?, ?, ?, ?)
                ON CONFLICT(slug) DO UPDATE SET name = excluded.name, description = excluded.description, comic_count = excluded.comic_count
                """,
                (g["slug"], g["name"], g.get("description", ""), g.get("comic_count", 0)),
            )

        author_slug_by_old_id = {int(a["id"]): a["slug"] for a in snapshot.get("authors", [])}
        trans_slug_by_old_id = {int(t["id"]): t["slug"] for t in snapshot.get("translators", [])}
        genre_slug_by_old_id = {int(g["id"]): g["slug"] for g in snapshot.get("genres", [])}
        comic_slug_by_old_id = {int(c["id"]): c["slug"] for c in snapshot.get("comics", [])}

        for c in snapshot.get("comics", []):
            a_slug = author_slug_by_old_id.get(int(c["author_id"])) if c.get("author_id") else None
            t_slug = trans_slug_by_old_id.get(int(c["translator_id"])) if c.get("translator_id") else None
            new_aid = conn.execute("SELECT id FROM authors WHERE slug = ?", (a_slug,)).fetchone()[0] if a_slug else None
            new_tid = conn.execute("SELECT id FROM translators WHERE slug = ?", (t_slug,)).fetchone()[0] if t_slug else None
            conn.execute(
                """
                INSERT INTO comics (
                    slug, title, alt_titles, description, cover_file_id, cover_gh_path,
                    status, author_id, translator_id, translator, doujinshi, characters,
                    is_featured, is_hidden, views_day, views_week, views_month, views_total,
                    likes_count, rating_avg, rating_count, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(slug) DO UPDATE SET
                    title = excluded.title,
                    alt_titles = excluded.alt_titles,
                    description = excluded.description,
                    cover_file_id = COALESCE(NULLIF(excluded.cover_file_id, ''), comics.cover_file_id),
                    cover_gh_path = COALESCE(NULLIF(excluded.cover_gh_path, ''), comics.cover_gh_path),
                    status = excluded.status,
                    author_id = excluded.author_id,
                    translator_id = excluded.translator_id,
                    translator = excluded.translator,
                    doujinshi = excluded.doujinshi,
                    characters = excluded.characters,
                    is_featured = excluded.is_featured,
                    is_hidden = excluded.is_hidden,
                    views_day = MAX(comics.views_day, excluded.views_day),
                    views_week = MAX(comics.views_week, excluded.views_week),
                    views_month = MAX(comics.views_month, excluded.views_month),
                    views_total = MAX(comics.views_total, excluded.views_total),
                    likes_count = MAX(comics.likes_count, excluded.likes_count),
                    rating_avg = excluded.rating_avg,
                    rating_count = MAX(comics.rating_count, excluded.rating_count),
                    updated_at = CASE WHEN COALESCE(excluded.updated_at, '') > COALESCE(comics.updated_at, '') THEN excluded.updated_at ELSE comics.updated_at END
                """,
                (
                    c["slug"], c["title"], c.get("alt_titles", ""), c.get("description", ""),
                    c.get("cover_file_id", ""), c.get("cover_gh_path", ""), c.get("status", "ongoing"),
                    new_aid, new_tid, c.get("translator", ""), c.get("doujinshi", ""), c.get("characters", ""),
                    c.get("is_featured", 0), c.get("is_hidden", 0),
                    c.get("views_day", 0), c.get("views_week", 0), c.get("views_month", 0), c.get("views_total", 0),
                    c.get("likes_count", 0), c.get("rating_avg", 5.0), c.get("rating_count", 1),
                    c.get("updated_at"),
                ),
            )

        for link in snapshot.get("comic_genres", []):
            cs = comic_slug_by_old_id.get(int(link["comic_id"]))
            gs = genre_slug_by_old_id.get(int(link["genre_id"]))
            if cs and gs:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO comic_genres (comic_id, genre_id)
                    SELECT c.id, g.id FROM comics c, genres g WHERE c.slug = ? AND g.slug = ?
                    """,
                    (cs, gs),
                )

        for ch in snapshot.get("chapters", []):
            cs = comic_slug_by_old_id.get(int(ch["comic_id"]))
            if not cs:
                continue
            row = conn.execute("SELECT id FROM comics WHERE slug = ?", (cs,)).fetchone()
            if not row:
                continue
            new_cid = row[0]
            conn.execute(
                """
                INSERT INTO chapters (comic_id, chapter_number, title, views, pages_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(comic_id, chapter_number) DO UPDATE SET
                    title = excluded.title,
                    views = MAX(chapters.views, excluded.views),
                    pages_json = CASE WHEN excluded.pages_json != '[]' THEN excluded.pages_json ELSE chapters.pages_json END
                """,
                (new_cid, ch["chapter_number"], ch.get("title", ""), ch.get("views", 0), ch.get("pages_json", "[]"), ch.get("created_at")),
            )

        for s in snapshot.get("site_settings", []):
            conn.execute(
                "INSERT INTO site_settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (s["key"], s["value"]),
            )
        for src in snapshot.get("sync_sources", []):
            existing_src = conn.execute("SELECT id FROM sync_sources WHERE name = ? LIMIT 1", (src["name"],)).fetchone()
            if existing_src:
                conn.execute(
                    "UPDATE sync_sources SET base_url = ?, feed_url = ?, is_active = ? WHERE id = ?",
                    (src["base_url"], src["feed_url"], src.get("is_active", 1), existing_src[0]),
                )
            else:
                conn.execute(
                    "INSERT INTO sync_sources (name, base_url, feed_url, adapter_type, is_active) VALUES (?, ?, ?, ?, ?)",
                    (src["name"], src["base_url"], src["feed_url"], src.get("adapter_type", "standard"), src.get("is_active", 1)),
                )
        for wl in snapshot.get("comic_watchlists", []):
            c_row = conn.execute("SELECT id FROM comics WHERE slug = ? LIMIT 1", (wl.get("comic_slug"),)).fetchone()
            s_row = conn.execute("SELECT id FROM sync_sources WHERE name = ? LIMIT 1", (wl.get("source_name"),)).fetchone()
            if c_row and s_row:
                conn.execute(
                    """
                    INSERT INTO comic_watchlists (
                        comic_id, source_id, source_comic_url, last_known_chapter,
                        avg_release_hours, check_interval_mins, priority, next_check_at,
                        last_checked_at, last_new_chapter_at, consecutive_errors, status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(comic_id) DO UPDATE SET
                        source_id = excluded.source_id,
                        source_comic_url = excluded.source_comic_url,
                        last_known_chapter = MAX(comic_watchlists.last_known_chapter, excluded.last_known_chapter),
                        status = excluded.status
                    """,
                    (
                        c_row[0], s_row[0], wl["source_comic_url"], wl.get("last_known_chapter", 0),
                        wl.get("avg_release_hours", 168), wl.get("check_interval_mins", 60), wl.get("priority", 5),
                        wl.get("next_check_at"), wl.get("last_checked_at"), wl.get("last_new_chapter_at"),
                        wl.get("consecutive_errors", 0), wl.get("status", "active"),
                    ),
                )
        for job in snapshot.get("sync_jobs", []):
            s_row = conn.execute("SELECT id FROM sync_sources WHERE name = ? LIMIT 1", (job.get("source_name"),)).fetchone()
            if not s_row:
                continue
            conn.execute(
                """
                INSERT INTO sync_jobs (
                    source_id, comic_slug, chapter_number, source_chapter_url,
                    chapter_title, status, retry_count, error_log, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(source_chapter_url) DO UPDATE SET
                    chapter_title = excluded.chapter_title,
                    status = CASE WHEN sync_jobs.status = 'published' THEN 'published' ELSE excluded.status END,
                    retry_count = excluded.retry_count,
                    error_log = excluded.error_log
                """,
                (
                    s_row[0], job["comic_slug"], job["chapter_number"], job["source_chapter_url"],
                    job.get("chapter_title", ""), job.get("status", "pending"), job.get("retry_count", 0),
                    job.get("error_log", ""), job.get("created_at"),
                ),
            )
        conn.commit()
    finally:
        conn.close()
    print(f"Restored snapshot into SQLite ({db_path}) successfully.")


def restore_to_d1(snapshot: dict, db_id: str):
    if not CF_ACCOUNT_ID or not CF_API_TOKEN:
        raise RuntimeError("Missing CF_ACCOUNT_ID or CF_API_TOKEN")

    with httpx.Client() as client:
        for i in range(0, len(snapshot.get("authors", [])), 45):
            sub = snapshot["authors"][i : i + 45]
            vals = ", ".join(["(?, ?)"] * len(sub))
            params = [x for a in sub for x in (a["slug"], a["name"])]
            d1_query(client, db_id, f"INSERT INTO authors (slug, name) VALUES {vals} ON CONFLICT(slug) DO UPDATE SET name = excluded.name", params)

        for i in range(0, len(snapshot.get("translators", [])), 45):
            sub = snapshot["translators"][i : i + 45]
            vals = ", ".join(["(?, ?)"] * len(sub))
            params = [x for t in sub for x in (t["slug"], t["name"])]
            d1_query(client, db_id, f"INSERT INTO translators (slug, name) VALUES {vals} ON CONFLICT(slug) DO UPDATE SET name = excluded.name", params)

        for i in range(0, len(snapshot.get("genres", [])), 20):
            sub = snapshot["genres"][i : i + 20]
            vals = ", ".join(["(?, ?, ?, ?)"] * len(sub))
            params = [x for g in sub for x in (g["slug"], g["name"], g.get("description", ""), g.get("comic_count", 0))]
            d1_query(
                client,
                db_id,
                f"INSERT INTO genres (slug, name, description, comic_count) VALUES {vals} "
                "ON CONFLICT(slug) DO UPDATE SET name = excluded.name, description = excluded.description, comic_count = excluded.comic_count",
                params,
            )

        author_slug_by_old_id = {int(a["id"]): a["slug"] for a in snapshot.get("authors", [])}
        trans_slug_by_old_id = {int(t["id"]): t["slug"] for t in snapshot.get("translators", [])}
        genre_slug_by_old_id = {int(g["id"]): g["slug"] for g in snapshot.get("genres", [])}
        comic_slug_by_old_id = {int(c["id"]): c["slug"] for c in snapshot.get("comics", [])}

        for c in snapshot.get("comics", []):
            a_slug = author_slug_by_old_id.get(int(c["author_id"])) if c.get("author_id") else None
            t_slug = trans_slug_by_old_id.get(int(c["translator_id"])) if c.get("translator_id") else None
            sql = """
            INSERT INTO comics (
                slug, title, alt_titles, description, cover_file_id, cover_gh_path,
                status, author_id, translator_id, translator, doujinshi, characters,
                is_featured, is_hidden, views_day, views_week, views_month, views_total,
                likes_count, rating_avg, rating_count, updated_at
            ) VALUES (
                ?, ?, ?, ?, ?, ?, ?,
                (SELECT id FROM authors WHERE slug = ? LIMIT 1),
                (SELECT id FROM translators WHERE slug = ? LIMIT 1),
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            )
            ON CONFLICT(slug) DO UPDATE SET
                title = excluded.title,
                alt_titles = excluded.alt_titles,
                description = excluded.description,
                cover_file_id = COALESCE(NULLIF(excluded.cover_file_id, ''), comics.cover_file_id),
                cover_gh_path = COALESCE(NULLIF(excluded.cover_gh_path, ''), comics.cover_gh_path),
                status = excluded.status,
                author_id = excluded.author_id,
                translator_id = excluded.translator_id,
                translator = excluded.translator,
                doujinshi = excluded.doujinshi,
                characters = excluded.characters,
                is_featured = excluded.is_featured,
                is_hidden = excluded.is_hidden,
                updated_at = excluded.updated_at
            """
            params = [
                c["slug"], c["title"], c.get("alt_titles", ""), c.get("description", ""),
                c.get("cover_file_id", ""), c.get("cover_gh_path", ""), c.get("status", "ongoing"),
                a_slug, t_slug, c.get("translator", ""), c.get("doujinshi", ""), c.get("characters", ""),
                c.get("is_featured", 0), c.get("is_hidden", 0),
                c.get("views_day", 0), c.get("views_week", 0), c.get("views_month", 0), c.get("views_total", 0),
                c.get("likes_count", 0), c.get("rating_avg", 5.0), c.get("rating_count", 1),
                c.get("updated_at"),
            ]
            d1_query(client, db_id, sql, params)

        links = [
            (comic_slug_by_old_id.get(int(l["comic_id"])), genre_slug_by_old_id.get(int(l["genre_id"])))
            for l in snapshot.get("comic_genres", [])
        ]
        links = [(cs, gs) for cs, gs in links if cs and gs]
        for i in range(0, len(links), 40):
            sub = links[i : i + 40]
            selects = " UNION ALL ".join(
                ["SELECT (SELECT id FROM comics WHERE slug = ? LIMIT 1), (SELECT id FROM genres WHERE slug = ? LIMIT 1)"] * len(sub)
            )
            params = [x for pair in sub for x in pair]
            d1_query(client, db_id, f"INSERT OR IGNORE INTO comic_genres (comic_id, genre_id) {selects}", params)

        chapters = snapshot.get("chapters", [])
        row_sql = "((SELECT id FROM comics WHERE slug = ? LIMIT 1), ?, ?, ?, ?, ?)"
        for i in range(0, len(chapters), 15):
            sub = chapters[i : i + 15]
            valid = [ch for ch in sub if comic_slug_by_old_id.get(int(ch["comic_id"]))]
            if not valid:
                continue
            vals = ", ".join([row_sql] * len(valid))
            params = []
            for ch in valid:
                cs = comic_slug_by_old_id[int(ch["comic_id"])]
                params.extend([cs, ch["chapter_number"], ch.get("title", ""), ch.get("views", 0), ch.get("pages_json", "[]"), ch.get("created_at")])
            d1_query(
                client,
                db_id,
                f"INSERT INTO chapters (comic_id, chapter_number, title, views, pages_json, created_at) VALUES {vals} "
                "ON CONFLICT(comic_id, chapter_number) DO UPDATE SET "
                "title = excluded.title, pages_json = CASE WHEN excluded.pages_json != '[]' THEN excluded.pages_json ELSE chapters.pages_json END",
                params,
            )

        for s in snapshot.get("site_settings", []):
            d1_query(
                client,
                db_id,
                "INSERT INTO site_settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                [s["key"], s["value"]],
            )
    print(f"Restored snapshot into Cloudflare D1 ({db_id}) successfully.")


def merge_snapshots_via_sqlite(remote_snapshot: dict, local_snapshot: dict, schema_source_db: str) -> dict:
    """Merge remote and local snapshots safely without ID collisions using a temporary SQLite DB."""
    fd, tmp_db = tempfile.mkstemp(prefix="merge_backup_", suffix=".db")
    os.close(fd)
    try:
        src_conn = sqlite3.connect(schema_source_db, timeout=30.0)
        try:
            ddl_rows = src_conn.execute(
                "SELECT sql FROM sqlite_master WHERE type IN ('table', 'index') AND name NOT LIKE 'sqlite_%' AND sql IS NOT NULL"
            ).fetchall()
        finally:
            src_conn.close()

        dst_conn = sqlite3.connect(tmp_db, timeout=30.0)
        try:
            for (ddl,) in ddl_rows:
                try:
                    dst_conn.execute(ddl)
                except Exception:
                    pass
            dst_conn.commit()
        finally:
            dst_conn.close()

        restore_to_sqlite(remote_snapshot, tmp_db)
        restore_to_sqlite(local_snapshot, tmp_db)
        return fetch_all_from_sqlite(tmp_db)
    finally:
        for p in (tmp_db, f"{tmp_db}-wal", f"{tmp_db}-shm"):
            if os.path.exists(p):
                try:
                    os.remove(p)
                except Exception:
                    pass


def main():
    parser = argparse.ArgumentParser(description="Backup/Restore D1 & SQLite to GH_BACKUP_REPO")
    parser.add_argument("--source", choices=["auto", "d1", "sqlite"], default="auto", help="Data source for backup export")
    parser.add_argument("--d1-id", default=D1_DATABASE_ID, help="Cloudflare D1 database ID")
    parser.add_argument("--restore-sqlite", action="store_true", help="Restore latest GitHub backup into local comic.db")
    parser.add_argument("--restore-d1", action="store_true", help="Restore latest GitHub backup into Cloudflare D1")
    parser.add_argument(
        "--merge-remote",
        action="store_true",
        default=os.getenv("BACKUP_MERGE_REMOTE", "0").strip() == "1",
        help="Merge local SQLite snapshot with latest GitHub remote snapshot before pushing (safe for sharded runners)",
    )
    parser.add_argument(
        "--merge-dbs",
        nargs="+",
        default=[],
        help="Merge multiple shard SQLite DB files into local comic.db before exporting/pushing",
    )
    parser.add_argument("--best-effort", action="store_true", help="Warn instead of failing with non-zero exit code")
    args = parser.parse_args()

    try:
        if args.merge_dbs:
            valid_dbs = [p for p in args.merge_dbs if os.path.exists(p)]
            if valid_dbs:
                base_db = DB_PATH if os.path.exists(DB_PATH) else valid_dbs[0]
                if base_db != DB_PATH:
                    shutil.copy2(base_db, DB_PATH)
                for extra_db in valid_dbs:
                    if os.path.abspath(extra_db) == os.path.abspath(DB_PATH):
                        continue
                    try:
                        extra_snap = fetch_all_from_sqlite(extra_db)
                        restore_to_sqlite(extra_snap, DB_PATH)
                    except Exception as me:
                        print(f"[Warn] Bỏ qua merge DB {extra_db}: {me}")
                print(f"[Merge DBs] Đã hợp nhất {len(valid_dbs)} shard SQLite DB vào {DB_PATH}.")

        if args.restore_sqlite or args.restore_d1:
            snapshot = download_snapshot_from_github()
            if args.restore_sqlite:
                restore_to_sqlite(snapshot, DB_PATH)
            if args.restore_d1:
                restore_to_d1(snapshot, args.d1_id)
            return

        snapshot = None
        if args.source == "d1":
            snapshot = fetch_all_from_d1(args.d1_id)
        elif args.source == "sqlite":
            snapshot = fetch_all_from_sqlite(DB_PATH)
        else:
            if CF_ACCOUNT_ID and CF_API_TOKEN:
                try:
                    snapshot = fetch_all_from_d1(args.d1_id)
                except Exception as e:
                    print(f"[Warn] D1 export failed ({e}), falling back to local SQLite...")
            if snapshot is None:
                snapshot = fetch_all_from_sqlite(DB_PATH)

        for attempt in range(1, 13):
            push_snapshot = snapshot
            if args.merge_remote and GH_BACKUP_REPO and GH_TOKEN and os.path.exists(DB_PATH):
                try:
                    remote_snap = download_snapshot_from_github()
                    push_snapshot = merge_snapshots_via_sqlite(remote_snap, snapshot, DB_PATH)
                    print(
                        f"[Merge Remote] Đã hợp nhất snapshot từ GitHub ({len(remote_snap.get('chapters', []))} remote chaps "
                        f"+ {len(snapshot.get('chapters', []))} local chaps -> {len(push_snapshot.get('chapters', []))} total)."
                    )
                except httpx.HTTPStatusError as he:
                    if he.response.status_code != 404:
                        print(f"[Warn] Không thể tải remote snapshot để merge ({he}), đẩy local snapshot...")
                except Exception as me:
                    print(f"[Warn] Merge remote thất bại ({me}), đẩy local snapshot...")

            data_files, manifest_files = build_backup_files(push_snapshot)
            try:
                push_backup_to_github(data_files, manifest_files)
                break
            except RuntimeError as err:
                if "FAST_FORWARD_CONFLICT" in str(err) and attempt < 12:
                    wait_s = min(15.0, 0.5 * attempt) + random.uniform(0.3, 2.5)
                    print(f"[Conflict Retry {attempt}/12] Nhánh main vừa được shard khác cập nhật, thử merge lại sau {wait_s:.1f}s...")
                    time.sleep(wait_s)
                    continue
                raise
    except Exception as e:
        if args.best_effort:
            print(f"[Warn] Backup operation failed (best-effort): {e}")
            return
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
