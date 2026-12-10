from datetime import datetime
from typing import Optional
from pydantic import BaseModel

class PageCreate(BaseModel):
    url: str

class PageResponse(BaseModel):
    id: int
    name: str
    url: str
    category: Optional[str] = None
    avatar_url: Optional[str] = None
    created_at: datetime
    reels_count: Optional[int] = 0

    class Config:
        from_attributes = True

class ReelResponse(BaseModel):
    id: int
    page_id: int
    reel_id: str
    title: Optional[str] = None
    video_url: str
    thumbnail_url: Optional[str] = None
    duration: int
    views: int
    published_at: Optional[datetime] = None
    local_path: Optional[str] = None
    downloaded_status: str
    created_at: datetime
    page_name: Optional[str] = None

    class Config:
        from_attributes = True

class SyncRequest(BaseModel):
    page_id: Optional[int] = None

class DownloadRequest(BaseModel):
    reel_id: int
