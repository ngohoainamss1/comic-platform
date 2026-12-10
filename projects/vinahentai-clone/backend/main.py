from fastapi import FastAPI, HTTPException, Depends, Query, Body
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session
import os
import random

from database import SessionLocal, init_db, Manga, Chapter, Category, Waifu
from seed import seed_data

app = FastAPI(title="VinaHentai Pro Enterprise API", version="3.0.0")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATIC_DIR = os.path.join(BASE_DIR, "frontend", "static")
TEMPLATES_DIR = os.path.join(BASE_DIR, "frontend", "templates")

if os.path.exists(STATIC_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# Dependency to get DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.on_event("startup")
async def startup_event():
    init_db()
    db = SessionLocal()
    if db.query(Manga).count() == 0:
        seed_data()
    db.close()

@app.get("/")
async def root():
    return {"message": "VinaHentai Pro API is online", "docs": "/docs", "web": "/web"}

@app.get("/api/manga")
async def get_manga_list(search: str = None, category: str = None, db: Session = Depends(get_db)):
    query = db.query(Manga)
    if search:
        query = query.filter(Manga.title.ilike(f"%{search}%") | Manga.author.ilike(f"%{search}%"))
    if category:
        query = query.filter(Manga.categories.any(Category.name == category))
    
    mangas = query.all()
    result = []
    for m in mangas:
        result.append({
            "id": m.id,
            "title": m.title,
            "slug": m.slug,
            "cover": m.cover,
            "views": m.views,
            "rating": m.rating,
            "latest_chapter": m.latest_chapter,
            "updated_at": m.updated_at,
            "categories": [c.name for c in m.categories],
            "author": m.author,
            "description": m.description
        })
    return result

@app.get("/api/manga/{manga_id}")
async def get_manga_detail(manga_id: int, db: Session = Depends(get_db)):
    manga = db.query(Manga).filter(Manga.id == manga_id).first()
    if not manga:
        raise HTTPException(status_code=404, detail="Manga not found")
    
    chapters_list = []
    for ch in manga.chapters:
        img_array = [i.strip() for i in ch.images.split(",") if i.strip()]
        chapters_list.append({
            "id": ch.id,
            "title": ch.title,
            "chapter_number": ch.chapter_number,
            "images": img_array
        })

    return {
        "id": manga.id,
        "title": manga.title,
        "slug": manga.slug,
        "cover": manga.cover,
        "views": manga.views,
        "rating": manga.rating,
        "latest_chapter": manga.latest_chapter,
        "updated_at": manga.updated_at,
        "categories": [c.name for c in manga.categories],
        "author": manga.author,
        "description": manga.description,
        "chapters": chapters_list
    }

@app.get("/api/ranking")
async def get_ranking(db: Session = Depends(get_db)):
    mangas = db.query(Manga).order_by(Manga.view_count_int.desc()).all()
    result = []
    for m in mangas:
        result.append({
            "id": m.id,
            "title": m.title,
            "cover": m.cover,
            "views": m.views,
            "rating": m.rating,
            "author": m.author,
            "latest_chapter": m.latest_chapter
        })
    return result

@app.post("/api/summon")
async def summon_waifu(db: Session = Depends(get_db)):
    waifus = db.query(Waifu).all()
    if not waifus:
        return {"success": False, "message": "No waifus found"}
    w = random.choice(waifus)
    return {
        "success": True,
        "waifu": {
            "name": w.name,
            "rarity": w.rarity,
            "img": w.image_url
        }
    }

@app.post("/api/upload")
async def upload_manga(data: dict = Body(...), db: Session = Depends(get_db)):
    title = data.get("title", "Truyện mới")
    author = data.get("author", "Anonymous")
    cover = data.get("cover", "https://images.unsplash.com/photo-1578632767115-351597cf2477?w=500")
    description = data.get("description", "Không có mô tả")

    new_manga = Manga(
        title=title,
        slug=title.lower().replace(" ", "-"),
        cover=cover,
        views="1.2K",
        view_count_int=1200,
        rating=5.0,
        latest_chapter="Chapter 1",
        updated_at="Vừa xong",
        author=author,
        description=description
    )
    
    # Assign default Romance category
    default_cat = db.query(Category).filter(Category.name == "Romance").first()
    if default_cat:
        new_manga.categories.append(default_cat)

    db.add(new_manga)
    db.commit()
    db.refresh(new_manga)

    # Add chapter 1
    new_chapter = Chapter(
        manga_id=new_manga.id,
        title="Chapter 1",
        chapter_number=1.0,
        images=cover + "," + cover
    )
    db.add(new_chapter)
    db.commit()

    return {"success": True, "message": "Đăng tải truyện thành công!", "manga_id": new_manga.id}

@app.get("/web", response_class=HTMLResponse)
async def serve_frontend():
    index_path = os.path.join(TEMPLATES_DIR, "index.html")
    if os.path.exists(index_path):
        with open(index_path, "r", encoding="utf-8") as f:
            return f.read()
    return "<h1>Frontend index.html not found</h1>"

if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
