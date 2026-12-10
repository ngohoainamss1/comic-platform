from sqlalchemy import create_engine, Column, Integer, String, Text, Float, DateTime, ForeignKey, Table
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
import datetime

SQLALCHEMY_DATABASE_URL = "sqlite:///./vinahentai_pro.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

# Association table for Manga and Categories (Many-to-Many)
manga_category = Table(
    'manga_category',
    Base.metadata,
    Column('manga_id', Integer, ForeignKey('mangas.id'), primary_key=True),
    Column('category_id', Integer, ForeignKey('categories.id'), primary_key=True)
)

class Manga(Base):
    __tablename__ = "mangas"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), index=True, nullable=False)
    slug = Column(String(255), unique=True, index=True, nullable=False)
    cover = Column(String(500), nullable=False)
    views = Column(String(50), default="1.0K")
    view_count_int = Column(Integer, default=1000)
    rating = Column(Float, default=4.9)
    latest_chapter = Column(String(50), default="Chapter 1")
    updated_at = Column(String(50), default="Vừa xong")
    description = Column(Text, nullable=True)
    author = Column(String(100), default="Unknown")
    
    chapters = relationship("Chapter", back_populates="manga", cascade="all, delete-orphan")
    categories = relationship("Category", secondary=manga_category, back_populates="mangas")

class Chapter(Base):
    __tablename__ = "chapters"

    id = Column(Integer, primary_key=True, index=True)
    manga_id = Column(Integer, ForeignKey("mangas.id"), nullable=False)
    title = Column(String(100), nullable=False)
    chapter_number = Column(Float, default=1.0)
    images = Column(Text, nullable=False)  # Stored as comma-separated URLs or JSON string
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    manga = relationship("Manga", back_populates="chapters")

class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), unique=True, nullable=False)
    slug = Column(String(50), unique=True, nullable=False)

    mangas = relationship("Manga", secondary=manga_category, back_populates="categories")

class Waifu(Base):
    __tablename__ = "waifus"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    rarity = Column(String(10), default="SSR")
    image_url = Column(String(500), nullable=False)

def init_db():
    Base.metadata.create_all(bind=engine)
