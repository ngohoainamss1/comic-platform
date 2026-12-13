# 🏛️ Architecture & System Specification: Comic Platform (Zero-Cost Serverless & Local SQLite)

This document defines the architectural blueprint, data flow, storage strategy, and operating guidelines for **Comic Platform** (`comic-platform`).

---

## 1. Core Architecture & Philosophy
* **Zero-Cost & Unlimited Storage**: Designed to cost \$0.00/month by utilizing **Telegram Channel Storage** as an object store for image assets (AVIF chapters/covers) and **Cloudflare Workers / Pages** for edge routing and frontend hosting.
* **Local & Serverless SQLite**: Powered by local SQLite (`comic.db`) for zero quota restrictions, bypassing external cloud database limits (such as Turso row-read quotas).
* **Automated Python Crawler**: High-performance multi-threaded scraper (`sync_manager.py`) leveraging React Router Turbo Stream payload decoding to extract exact chapter page orders without cross-chapter image leaks.

---

## 2. System Components & Data Flow

```mermaid
graph TD
    A[VinaHentai Source] -->|Python Scraper & Turbo Stream Decoder| B[Local Processing & libvips]
    B -->|Clean Watermark & Compress AVIF| C[Telegram Storage Channel]
    B -->|Store Metadata & File IDs| D[Local SQLite: comic.db]
    D -->|Query API| E[Cloudflare Worker / Edge API]
    E -->|Sign URL & Stream Bytes| F[React PWA Frontend]
    G[GitHub Actions Automation] -->|Cron / Auto-Ingest / Process Jobs| B
```

### Component Breakdown
1. **Scraping & Ingestion (`scripts/crawler/`)**:
   - `adapters/standard.py`: Fetches catalog pages and decodes React Router Turbo Stream chunks (`window.__reactRouterContext.streamController.enqueue`) to retrieve metadata and exact chapter image arrays.
   - `sync_manager.py`: Manages the smart watchlist, deduplicates jobs, runs multi-threaded chapter/image workers (`10x10`), and coordinates database updates.
2. **Pipeline & Media Processing (`scripts/pipeline/`)**:
   - `slicer.py`: Normalizes images, slices webtoon strips to target height (`3600px`), and packs strips efficiently.
   - `compressor.py`: Compresses images to AVIF format with optimal quality and effort settings.
   - `uploader.py`: Uploads processed AVIF pages to Telegram Storage via `sendDocument` or `sendMediaGroup`.
3. **Backend API (`apps/worker/`)**:
   - Built with **Hono** on Cloudflare Workers.
   - Reads directly from local SQLite (`comic.db`), signs secure HMAC image URLs, and proxies image streaming from Telegram with edge caching.
4. **Frontend PWA (`apps/web/`)**:
   - Built with React, Vite, and Tailwind CSS.
   - Mobile-first responsive comic reader with multi-theme support (OLED, Dim, Warm), vertical/horizontal reading modes, reading progress tracking, and PWA offline capability.
5. **Automation (`.github/workflows/`)**:
   - `auto-ingest.yml`: Cron-based scheduled background sync (`*/30 * * * *`) for continuous automated chapter discovery and ingestion.
   - `process-jobs.yml`: Long-running batch job runner (up to 6 hours) for high-throughput synchronization.

---

## 3. Database Schema (`comic.db`)
* `comics`: Stores comic metadata (`slug`, `title`, `alt_titles`, `description`, `cover_file_id`, `status`, `views_total`, `rating_avg`, `author_id`, `translator_id`, `doujinshi`, `characters`, `likes_count`).
* `chapters`: Stores chapter information (`comic_id`, `chapter_number`, `title`, `views`, `created_at`).
* `chapter_pages`: Maps chapters to AVIF pages (`chapter_id`, `page_index`, `tg_file_id`, `gh_fallback_path`, `width`, `height`, `format`).
* `genres` & `comic_genres`: Handles many-to-many comic categorization.
* `sync_jobs` & `comic_watchlists`: Tracks crawler progress, retry states, and adaptive polling schedules.

---

## 4. Operating Rules for AI & Developers
1. **Zero-Cost Constraint**: Always prioritize local SQLite (`comic.db`) and Telegram Storage over paid external databases or S3 buckets.
2. **Data Integrity**: Never drop or corrupt core tables (`comics`, `chapters`, `chapter_pages`) during database migrations or maintenance scripts.
3. **Quality First**: When updating scrapers or pipeline scripts, verify image order, ensure no cross-chapter image leaks, and validate AVIF compression output.
4. **Transparent Documentation**: Keep architecture specs and Git commits clear and descriptive.
