import os
from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import List, Optional

from .database import engine, Base, get_db
from .models import PageModel, ReelModel
from .schemas import PageCreate, PageResponse, ReelResponse, SyncRequest, DownloadRequest
from .scraper import FacebookScraper

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Facebook Page & Reels Manager", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs("data/downloads", exist_ok=True)
app.mount("/downloads", StaticFiles(directory="data/downloads"), name="downloads")
app.mount("/static", StaticFiles(directory="frontend/static"), name="static")

scraper = FacebookScraper()

@app.post("/api/pages", response_model=PageResponse)
def add_page(payload: PageCreate, db: Session = Depends(get_db)):
    existing = db.query(PageModel).filter(PageModel.url == payload.url).first()
    if existing:
        raise HTTPException(status_code=400, detail="Page URL already saved.")
    
    meta = scraper.fetch_page_metadata(payload.url)
    page = PageModel(
        name=meta["name"],
        url=meta["url"],
        category=meta["category"],
        avatar_url=meta["avatar_url"]
    )
    db.add(page)
    db.commit()
    db.refresh(page)
    
    reels_data = scraper.fetch_reels_for_page(page.url, limit=10)
    for rd in reels_data:
        exists_reel = db.query(ReelModel).filter(ReelModel.reel_id == rd["reel_id"]).first()
        if not exists_reel:
            reel = ReelModel(
                page_id=page.id,
                reel_id=rd["reel_id"],
                title=rd["title"],
                video_url=rd["video_url"],
                thumbnail_url=rd["thumbnail_url"],
                duration=rd["duration"],
                views=rd["views"],
                published_at=rd["published_at"],
                downloaded_status="pending"
            )
            db.add(reel)
    db.commit()
    
    setattr(page, "reels_count", len(page.reels))
    return page

@app.get("/api/pages", response_model=List[PageResponse])
def get_pages(db: Session = Depends(get_db)):
    pages = db.query(PageModel).all()
    result = []
    for p in pages:
        p_dict = PageResponse.from_orm(p)
        p_dict.reels_count = len(p.reels)
        result.append(p_dict)
    return result

@app.delete("/api/pages/{page_id}")
def delete_page(page_id: int, db: Session = Depends(get_db)):
    page = db.query(PageModel).filter(PageModel.id == page_id).first()
    if not page:
        raise HTTPException(status_code=404, detail="Page not found")
    db.delete(page)
    db.commit()
    return {"status": "success", "message": "Page deleted"}

@app.get("/api/reels", response_model=List[ReelResponse])
def get_reels(
    page_id: Optional[int] = None,
    search: Optional[str] = None,
    downloaded_only: bool = False,
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    query = db.query(ReelModel)
    if page_id:
        query = query.filter(ReelModel.page_id == page_id)
    if search:
        query = query.filter(ReelModel.title.ilike(f"%{search}%"))
    if downloaded_only:
        query = query.filter(ReelModel.downloaded_status == "completed")
    
    reels = query.offset(offset).limit(limit).all()
    result = []
    for r in reels:
        r_resp = ReelResponse.from_orm(r)
        r_resp.page_name = r.page.name if r.page else "Unknown"
        result.append(r_resp)
    return result

def background_sync_worker(page_id: Optional[int] = None):
    from .database import SessionLocal
    db = SessionLocal()
    try:
        pages = [db.query(PageModel).filter(PageModel.id == page_id).first()] if page_id else db.query(PageModel).all()
        for page in pages:
            if not page:
                continue
            reels_data = scraper.fetch_reels_for_page(page.url, limit=20)
            for rd in reels_data:
                exists = db.query(ReelModel).filter(ReelModel.reel_id == rd["reel_id"]).first()
                if not exists:
                    reel = ReelModel(
                        page_id=page.id,
                        reel_id=rd["reel_id"],
                        title=rd["title"],
                        video_url=rd["video_url"],
                        thumbnail_url=rd["thumbnail_url"],
                        duration=rd["duration"],
                        views=rd["views"],
                        published_at=rd["published_at"],
                        downloaded_status="pending"
                    )
                    db.add(reel)
            db.commit()
    finally:
        db.close()

@app.post("/api/reels/sync")
def sync_reels(payload: SyncRequest, background_tasks: BackgroundTasks):
    background_tasks.add_task(background_sync_worker, payload.page_id)
    return {"status": "success", "message": "Sync started in background."}

def background_download_worker(reel_id: int):
    from .database import SessionLocal
    db = SessionLocal()
    try:
        reel = db.query(ReelModel).filter(ReelModel.id == reel_id).first()
        if not reel:
            return
        reel.downloaded_status = "downloading"
        db.commit()

        path = scraper.download_reel(reel.video_url, reel.reel_id)
        reel.local_path = path
        reel.downloaded_status = "completed"
        db.commit()
    except Exception as e:
        if reel:
            reel.downloaded_status = "failed"
            db.commit()
    finally:
        db.close()

@app.post("/api/reels/download")
def download_reel(payload: DownloadRequest, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    reel = db.query(ReelModel).filter(ReelModel.id == payload.reel_id).first()
    if not reel:
        raise HTTPException(status_code=404, detail="Reel not found")
    
    background_tasks.add_task(background_download_worker, reel.id)
    return {"status": "success", "message": "Download started."}

@app.get("/api/stats")
def get_stats(db: Session = Depends(get_db)):
    total_pages = db.query(PageModel).count()
    total_reels = db.query(ReelModel).count()
    downloaded_reels = db.query(ReelModel).filter(ReelModel.downloaded_status == "completed").count()
    
    total_size = 0
    download_dir = "data/downloads"
    if os.path.exists(download_dir):
        for f in os.listdir(download_dir):
            fp = os.path.join(download_dir, f)
            if os.path.isfile(fp):
                total_size += os.path.getsize(fp)
                
    return {
        "total_pages": total_pages,
        "total_reels": total_reels,
        "downloaded_reels": downloaded_reels,
        "storage_mb": round(total_size / (1024 * 1024), 2)
    }

@app.get("/")
def serve_frontend():
    return FileResponse("frontend/index.html")
