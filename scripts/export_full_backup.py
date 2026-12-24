import os
import json
import sqlite3
import shutil
import subprocess
from dotenv import load_dotenv

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))

DB_PATH = os.path.join(PROJECT_ROOT, "comic.db")
BACKUP_REPO_DIR = os.path.join(PROJECT_ROOT, "..", "comic-backup-local")

def export_and_push_full_backup():
    print("[Full Backup Export] Đọc dữ liệu từ SQLite local...")
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    
    genres = [dict(row) for row in conn.execute("SELECT id, slug, name, description, comic_count FROM genres ORDER BY name ASC").fetchall()]
    
    comics_raw = conn.execute("""
        SELECT c.*, 
               a.id AS author_obj_id, a.slug AS author_obj_slug, a.name AS author_obj_name,
               t.id AS translator_obj_id, t.slug AS translator_obj_slug, t.name AS translator_obj_name
        FROM comics c 
        LEFT JOIN authors a ON c.author_id = a.id 
        LEFT JOIN translators t ON c.translator_id = t.id 
        WHERE COALESCE(c.is_hidden, 0) = 0 
        ORDER BY c.updated_at DESC
    """).fetchall()
    
    comic_genres_raw = conn.execute("SELECT cg.comic_id, g.slug FROM comic_genres cg JOIN genres g ON cg.genre_id = g.id").fetchall()
    comic_genres_map = {}
    for row in comic_genres_raw:
        comic_genres_map.setdefault(row["comic_id"], []).append(row["slug"])
    
    chapters_raw = conn.execute("""
        SELECT ch.id, ch.comic_id, ch.chapter_number, ch.title, ch.views, ch.pages_json, ch.created_at, c.slug AS comic_slug, c.title AS comic_title
        FROM chapters ch 
        JOIN comics c ON ch.comic_id = c.id
        WHERE COALESCE(c.is_hidden, 0) = 0
        ORDER BY ch.comic_id ASC, ch.chapter_number ASC
    """).fetchall()
    
    chapters_map = {}
    chapters_list = []
    for row in chapters_raw:
        ch_dict = dict(row)
        ch_id = int(ch_dict["id"])
        raw_pj = ch_dict.get("pages_json")
        if not raw_pj or raw_pj == "[]":
            pages = conn.execute(
                "SELECT tg_file_id, gh_fallback_path, width, height, format FROM chapter_pages WHERE chapter_id = ? ORDER BY page_index ASC",
                (ch_id,)
            ).fetchall()
            packed = [[str(p[0]), str(p[1] or ""), int(p[2] or 1080), int(p[3] or 1400), str(p[4] or "avif")] for p in pages]
            ch_dict["pages_json"] = packed
        else:
            try:
                ch_dict["pages_json"] = json.loads(raw_pj)
            except:
                ch_dict["pages_json"] = []
        
        chapters_map[ch_id] = ch_dict
        chapters_list.append(ch_dict)

    conn.close()

    chapters_by_comic = {}
    for ch in chapters_list:
        cid = int(ch["comic_id"])
        chapters_by_comic.setdefault(cid, []).append(ch)

    catalog_comics = []
    for row in comics_raw:
        c = dict(row)
        cid = int(c["id"])
        c_chaps = sorted(chapters_by_comic.get(cid, []), key=lambda x: float(x.get("chapter_number") or 0), reverse=True)
        latest_chaps = [{
            "id": int(ch["id"]),
            "chapter_number": float(ch["chapter_number"]) if float(ch["chapter_number"]) % 1 != 0 else int(float(ch["chapter_number"])),
            "title": ch.get("title", ""),
            "created_at": ch.get("created_at", "")
        } for ch in c_chaps[:2]]
        
        all_chaps_summary = [{
            "id": int(ch["id"]),
            "chapter_number": float(ch["chapter_number"]) if float(ch["chapter_number"]) % 1 != 0 else int(float(ch["chapter_number"])),
            "title": ch.get("title", ""),
            "created_at": ch.get("created_at", "")
        } for ch in c_chaps]

        author_obj = None
        if c.get("author_obj_id"):
            author_obj = {
                "id": int(c["author_obj_id"]),
                "slug": c["author_obj_slug"],
                "name": c["author_obj_name"]
            }

        translator_obj = None
        if c.get("translator_obj_id"):
            translator_obj = {
                "id": int(c["translator_obj_id"]),
                "slug": c["translator_obj_slug"],
                "name": c["translator_obj_name"]
            }

        catalog_comics.append({
            "id": cid,
            "slug": c["slug"],
            "title": c["title"],
            "alt_titles": c.get("alt_titles", ""),
            "description": c.get("description", ""),
            "cover_file_id": c.get("cover_file_id", ""),
            "cover_gh_path": c.get("cover_gh_path", ""),
            "status": c.get("status", "ongoing"),
            "is_featured": int(c.get("is_featured", 0)),
            "views_day": int(c.get("views_day", 0)),
            "views_week": int(c.get("views_week", 0)),
            "views_month": int(c.get("views_month", 0)),
            "views_total": int(c.get("views_total", 0)),
            "likes_count": int(c.get("likes_count", 0)),
            "rating_avg": float(c.get("rating_avg", 5.0)),
            "rating_count": int(c.get("rating_count", 1)),
            "updated_at": c.get("updated_at", ""),
            "translator": c.get("translator", ""),
            "doujinshi": c.get("doujinshi", ""),
            "characters": c.get("characters", ""),
            "author": author_obj,
            "translator_obj": translator_obj,
            "genre_slugs": comic_genres_map.get(cid, []),
            "latest_chapter": latest_chaps[0]["chapter_number"] if latest_chaps else None,
            "latest_chapter_id": latest_chaps[0]["id"] if latest_chaps else None,
            "latest_chapters": latest_chaps,
            "chapters": all_chaps_summary,
        })

    if not os.path.exists(os.path.join(BACKUP_REPO_DIR, ".git")):
        if os.path.exists(BACKUP_REPO_DIR):
            try:
                shutil.rmtree(BACKUP_REPO_DIR)
            except Exception:
                subprocess.run(["cmd.exe", "/c", "rmdir", "/s", "/q", BACKUP_REPO_DIR], check=False)
        os.makedirs(BACKUP_REPO_DIR, exist_ok=True)
        print("[Full Backup] Cloning repo ngohoainamss1/comic-backup (--depth 1)...")
        subprocess.run(["git", "clone", "--depth", "1", "https://github.com/ngohoainamss1/comic-backup.git", BACKUP_REPO_DIR], check=True)
    else:
        print("[Full Backup] Cập nhật repo local comic-backup...")
        subprocess.run(["git", "fetch", "--depth", "1", "origin", "main"], cwd=BACKUP_REPO_DIR, check=False)
        subprocess.run(["git", "reset", "--hard", "origin/main"], cwd=BACKUP_REPO_DIR, check=False)

    db_backup_dir = os.path.join(BACKUP_REPO_DIR, "db-backup")
    os.makedirs(db_backup_dir, exist_ok=True)

    with open(os.path.join(db_backup_dir, "genres.json"), "w", encoding="utf-8") as f:
        json.dump(genres, f, ensure_ascii=False, separators=(",", ":"))

    with open(os.path.join(db_backup_dir, "comics.json"), "w", encoding="utf-8") as f:
        json.dump(catalog_comics, f, ensure_ascii=False, separators=(",", ":"))

    with open(os.path.join(db_backup_dir, "chapters.json"), "w", encoding="utf-8") as f:
        json.dump(chapters_map, f, ensure_ascii=False, separators=(",", ":"))

    comics_dir = os.path.join(db_backup_dir, "comics")
    chapters_dir = os.path.join(db_backup_dir, "chapters")
    os.makedirs(comics_dir, exist_ok=True)
    os.makedirs(chapters_dir, exist_ok=True)

    def _win_path(p):
        ap = os.path.abspath(p)
        if os.name == "nt" and not ap.startswith("\\\\?\\"):
            return "\\\\?\\" + ap
        return ap

    for item in catalog_comics:
        slug = str(item.get("slug") or "").strip()
        if not slug or len(slug) > 240:
            continue
        try:
            with open(_win_path(os.path.join(comics_dir, f"{slug}.json")), "w", encoding="utf-8") as f:
                json.dump(item, f, ensure_ascii=False, separators=(",", ":"))
        except OSError:
            pass

    for ch_id_str, ch_obj in chapters_map.items():
        with open(_win_path(os.path.join(chapters_dir, f"{ch_id_str}.json")), "w", encoding="utf-8") as f:
            json.dump(ch_obj, f, ensure_ascii=False, separators=(",", ":"))

    pages_dir = os.path.join(db_backup_dir, "pages")
    os.makedirs(pages_dir, exist_ok=True)
    visible_comics = [c for c in catalog_comics if not c.get("is_hidden")]
    for p in range(1, 6):
        offset = (p - 1) * 24
        page_items = visible_comics[offset : offset + 24]
        with open(_win_path(os.path.join(pages_dir, f"latest_{p}.json")), "w", encoding="utf-8") as f:
            json.dump({"items": page_items, "total": len(visible_comics)}, f, ensure_ascii=False, separators=(",", ":"))

    lite_comics = [
        {k: v for k, v in c.items() if k not in ("description", "author", "translator_obj", "chapters")}
        for c in catalog_comics
    ]
    with open(_win_path(os.path.join(db_backup_dir, "comics_lite.json")), "w", encoding="utf-8") as f:
        json.dump(lite_comics, f, ensure_ascii=False, separators=(",", ":"))

    print(f"[Full Backup] Đã ghi genres.json, comics.json ({len(catalog_comics)} bộ), comics_lite.json, pages/latest_1..5.json, chapters.json ({len(chapters_map)} chương) và các file chi tiết vào {db_backup_dir}")

    print("[Full Backup] Đang push lên repo backup...")
    subprocess.run(["git", "config", "core.longpaths", "true"], cwd=BACKUP_REPO_DIR, check=False)
    subprocess.run(["git", "add", "db-backup/genres.json", "db-backup/comics.json", "db-backup/comics_lite.json", "db-backup/pages", "db-backup/chapters.json", "db-backup/comics", "db-backup/chapters"], cwd=BACKUP_REPO_DIR, check=True)
    subprocess.run(["git", "commit", "-m", "backup: full catalog with genres, authors and translators"], cwd=BACKUP_REPO_DIR, check=False)
    subprocess.run(["git", "push", "origin", "HEAD:main", "--force"], cwd=BACKUP_REPO_DIR, check=True)
    print("[Full Backup] 🎉 Đã push thành công lên comic-backup!")

if __name__ == "__main__":
    export_and_push_full_backup()
