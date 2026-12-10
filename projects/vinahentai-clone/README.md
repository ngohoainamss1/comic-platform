# VinaHentai Pro Clone (Enterprise Web App)

A fully-featured, production-grade web application clone inspired by `vinahentai.vip`, built with high standards (FastAPI backend + Tailwind CSS responsive dark UI + dynamic manga grid & reader modal).

## Architecture
- **Backend**: FastAPI (`backend/main.py`) providing RESTful JSON API endpoints for manga catalog, search, categories, and detail views.
- **Frontend**: Responsive Single Page App template (`frontend/templates/index.html`) styled with Tailwind CSS (Dark Mode), featuring hero banner, interactive category pills, search bar, manga grid cards with real-time views/ratings, and detail/chapter modal reader.
- **Runner**: `run.py` for effortless startup.

## Quick Start
```bash
python projects/vinahentai-clone/run.py
```
Open [http://127.0.0.1:8000/web](http://127.0.0.1:8000/web) in your browser.
