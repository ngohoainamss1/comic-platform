import os
import json
import sqlite3
import subprocess
from dotenv import load_dotenv

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))

DB_PATH = os.path.join(PROJECT_ROOT, "comic.db")
GH_TOKEN = os.getenv("GH_TOKEN", "").strip()
GH_BACKUP_REPO = os.getenv("GH_BACKUP_REPO", "").strip()

def push_direct():
    print("[Direct Push] Đọc dữ liệu từ SQLite local...")
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    
    genres = [dict(row) for row in conn.execute("SELECT id, slug, name, description, comic_count FROM genres ORDER BY name ASC").fetchall()]
    comics = [dict(row) for row in conn.execute("SELECT id, slug, title, alt_titles, description, cover_file_id, cover_gh_path, status, views_total, rating_avg, updated_at FROM comics WHERE COALESCE(is_hidden, 0) = 0 ORDER BY updated_at DESC").fetchall()]
    chapters = [dict(row) for row in conn.execute("SELECT id, comic_id, chapter_number, title, created_at FROM chapters ORDER BY comic_id ASC, chapter_number ASC").fetchall()]
    conn.close()

    chapters_by_comic = {}
    for ch in chapters:
        cid = int(ch["comic_id"])
        chapters_by_comic.setdefault(cid, []).append(ch)

    catalog_comics = []
    for c in comics:
        cid = int(c["id"])
        c_chaps = sorted(chapters_by_comic.get(cid, []), key=lambda x: float(x.get("chapter_number") or 0), reverse=True)
        latest_chaps = [{"id": int(ch["id"]), "chapter_number": float(ch["chapter_number"]) if float(ch["chapter_number"]) % 1 != 0 else int(float(ch["chapter_number"])), "title": ch.get("title", ""), "created_at": ch.get("created_at", "")} for ch in c_chaps[:2]]
        
        catalog_comics.append({
            "id": cid,
            "slug": c["slug"],
            "title": c["title"],
            "alt_titles": c.get("alt_titles", ""),
            "description": c.get("description", ""),
            "cover_file_id": c.get("cover_file_id", ""),
            "cover_gh_path": c.get("cover_gh_path", ""),
            "status": c.get("status", "ongoing"),
            "is_featured": 0,
            "views_day": 0,
            "views_week": 0,
            "views_month": 0,
            "views_total": int(c.get("views_total", 0)),
            "likes_count": 0,
            "rating_avg": float(c.get("rating_avg", 5.0)),
            "rating_count": 1,
            "updated_at": c.get("updated_at", ""),
            "translator": "",
            "doujinshi": "",
            "characters": "",
            "author": None,
            "translator_obj": None,
            "genre_slugs": [],
            "latest_chapter": latest_chaps[0]["chapter_number"] if latest_chaps else None,
            "latest_chapter_id": latest_chaps[0]["id"] if latest_chaps else None,
            "latest_chapters": latest_chaps,
        })

    db_backup_dir = os.path.join(PROJECT_ROOT, "db-backup")
    os.makedirs(db_backup_dir, exist_ok=True)

    with open(os.path.join(db_backup_dir, "genres.json"), "w", encoding="utf-8") as f:
        json.dump(genres, f, ensure_ascii=False, separators=(",", ":"))

    with open(os.path.join(db_backup_dir, "comics.json"), "w", encoding="utf-8") as f:
        json.dump(catalog_comics, f, ensure_ascii=False, separators=(",", ":"))

    print(f"[Direct Push] Đã ghi file backup ({len(catalog_comics)} bộ) vào {db_backup_dir}")

    auth_url = f"https://{GH_TOKEN}@github.com/{GH_BACKUP_REPO}.git"
    
    try:
        subprocess.run(["git", "remote", "remove", "backup_target"], cwd=PROJECT_ROOT, check=False)
        subprocess.run(["git", "remote", "add", "backup_target", auth_url], cwd=PROJECT_ROOT, check=True)
        subprocess.run(["git", "add", "db-backup/genres.json", "db-backup/comics.json"], cwd=PROJECT_ROOT, check=True)
        subprocess.run(["git", "commit", "-m", "backup: slim catalog comics and genres"], cwd=PROJECT_ROOT, check=False)
        print("[Direct Push] Đang đẩy lên backup_target main...")
        subprocess.run(["git", "push", "backup_target", "main:main", "--force"], cwd=PROJECT_ROOT, check=True)
        print("[Direct Push] 🎉 Đã push thành công lên comic-backup!")
    except Exception as e:
        print(f"[Direct Push] Lỗi: {e}")

if __name__ == "__main__":
    push_direct()
