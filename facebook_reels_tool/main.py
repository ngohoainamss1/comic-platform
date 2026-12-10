from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
import os
import sqlite3
from datetime import datetime

from database import init_db, get_db
from scraper import fetch_page_info, fetch_page_reels, download_reel_video, STORAGE_DIR

app = FastAPI(title="ReelVault Local - Facebook Page & Reels Manager", version="1.0.0")

@app.on_event("startup")
def startup_event():
    init_db()

# Mount storage & static
os.makedirs(STORAGE_DIR, exist_ok=True)
app.mount("/storage", StaticFiles(directory=os.path.join(os.path.dirname(__file__), "storage")), name="storage")

static_dir = os.path.join(os.path.dirname(__file__), "static")
os.makedirs(static_dir, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_dir), name="static")

class PageCreate(BaseModel):
    url: str
    category: str = "Chung"
    tags: str = ""

@app.get("/")
def read_root():
    index_path = os.path.join(static_dir, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "ReelVault API đang hoạt động. Vui lòng thêm tệp index.html vào thư mục static/."}

@app.get("/api/stats")
def get_stats():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM pages")
    total_pages = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM reels")
    total_reels = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM reels WHERE is_downloaded = 1")
    downloaded_reels = cursor.fetchone()[0]
    
    total_size = 0
    for dirpath, dirnames, filenames in os.walk(STORAGE_DIR):
        for f in filenames:
            fp = os.path.join(dirpath, f)
            if os.path.exists(fp):
                total_size += os.path.getsize(fp)
                
    conn.close()
    return {
        "total_pages": total_pages,
        "total_reels": total_reels,
        "downloaded_reels": downloaded_reels,
        "storage_size_mb": round(total_size / (1024 * 1024), 2)
    }

@app.get("/api/pages")
def list_pages():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM pages ORDER BY id DESC")
    pages = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return pages

@app.post("/api/pages")
def add_page(payload: PageCreate):
    conn = get_db()
    cursor = conn.cursor()
    
    info = fetch_page_info(payload.url)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    try:
        cursor.execute("""
        INSERT INTO pages (name, url, category, avatar_url, followers, tags, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (info["name"], info["url"], payload.category, info["avatar_url"], info["followers"], payload.tags, now))
        page_id = cursor.lastrowid
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        raise HTTPException(status_code=400, detail="Kênh Facebook này đã tồn tại trong hệ thống!")
    
    conn.close()
    return {"success": True, "page_id": page_id, "name": info["name"]}

@app.delete("/api/pages/{page_id}")
def delete_page(page_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM pages WHERE id = ?", (page_id,))
    cursor.execute("DELETE FROM reels WHERE page_id = ?", (page_id,))
    conn.commit()
    conn.close()
    return {"success": True}

@app.post("/api/pages/{page_id}/sync")
def sync_page_reels(page_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM pages WHERE id = ?", (page_id,))
    page = cursor.fetchone()
    if not page:
        conn.close()
        raise HTTPException(status_code=404, detail="Không tìm thấy trang")
    
    page_url = page["url"]
    reels_data = fetch_page_reels(page_url, limit=10)
    
    added_count = 0
    for r in reels_data:
        try:
            cursor.execute("""
            INSERT OR IGNORE INTO reels (page_id, reel_id, title, video_url, thumbnail_url, duration, views, published_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (page_id, r["reel_id"], r["title"], r["video_url"], r["thumbnail_url"], r["duration"], r["views"], r["published_at"]))
            if cursor.rowcount > 0:
                added_count += 1
        except Exception as e:
            pass
            
    conn.commit()
    conn.close()
    return {"success": True, "added_reels": added_count}

@app.get("/api/reels")
def list_reels(page_id: int = None, downloaded: int = None, search: str = None):
    conn = get_db()
    cursor = conn.cursor()
    
    query = "SELECT r.*, p.name as page_name, p.avatar_url as page_avatar FROM reels r JOIN pages p ON r.page_id = p.id WHERE 1=1"
    params = []
    
    if page_id:
        query += " AND r.page_id = ?"
        params.append(page_id)
    if downloaded is not None:
        query += " AND r.is_downloaded = ?"
        params.append(downloaded)
    if search:
        query += " AND (r.title LIKE ? OR p.name LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%"])
        
    query += " ORDER BY r.id DESC"
    cursor.execute(query, params)
    reels = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return reels

@app.post("/api/reels/{reel_id}/download")
def download_reel(reel_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM reels WHERE id = ?", (reel_id,))
    reel = cursor.fetchone()
    if not reel:
        conn.close()
        raise HTTPException(status_code=404, detail="Không tìm thấy Reel")
        
    filename, local_path = download_reel_video(reel["video_url"], f"reel_{reel_id}")
    
    cursor.execute("""
    UPDATE reels SET is_downloaded = 1, local_path = ? WHERE id = ?
    """, (f"/storage/reels/{filename}", reel_id))
    conn.commit()
    conn.close()
    return {"success": True, "local_path": f"/storage/reels/{filename}"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
