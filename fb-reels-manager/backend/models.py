from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from .database import Base

class PageModel(Base):
    __tablename__ = "pages"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    url = Column(String, unique=True, index=True)
    category = Column(String, nullable=True)
    avatar_url = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    reels = relationship("ReelModel", back_populates="page", cascade="all, delete-orphan")

class ReelModel(Base):
    __tablename__ = "reels"

    id = Column(Integer, primary_key=True, index=True)
    page_id = Column(Integer, ForeignKey("pages.id"))
    reel_id = Column(String, unique=True, index=True)
    title = Column(Text, nullable=True)
    video_url = Column(String)
    thumbnail_url = Column(String, nullable=True)
    duration = Column(Integer, default=0)
    views = Column(Integer, default=0)
    published_at = Column(DateTime, nullable=True)
    local_path = Column(String, nullable=True)
    downloaded_status = Column(String, default="pending") # pending, downloading, completed, failed
    created_at = Column(DateTime, default=datetime.utcnow)

    page = relationship("PageModel", back_populates="reels")
