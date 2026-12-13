---
name: comic-platform-ops
description: >
  Continuous optimization, health monitoring, database synchronization, and automated verification
  for the high-performance comic platform (Hono backend, SQLite/D1 database, React PWA frontend, and crawler/pipeline scripts).
---

# Comic Platform Continuous Optimization & Monitoring Skill

This skill provides comprehensive operational runbooks, diagnostic scripts, and optimization guidelines for managing, monitoring, and scaling the comic platform.

## Key Operational Domains

1. **Database & Sync Management (`scripts/`)**:
   - SQLite (`comic.db`) local persistence & Cloudflare D1 synchronization (`sync_sqlite_to_d1.py`, `sync_db_to_d1_admin.py`).
   - Backup & Disaster Recovery (`backup_d1_and_sqlite.py`).
   - Catalog resetting and seeding (`reset_catalog.py`, `seed_turso.py`).

2. **Ingestion & Pipeline (`scripts/crawler/`, `scripts/pipeline/`)**:
   - Automated RSS/HTML web crawlers with turbo stream decoding and deduplication.
   - High-throughput image processing (`compressor.py`, `slicer.py`, `watermark_cleaner.py`) utilizing `pyvips` and OpenCV.

3. **Backend & API (`apps/worker/`)**:
   - Cloudflare Workers Hono API routes with edge proxy caching (`caches.default`) and HMAC signing.

4. **Frontend PWA (`apps/web/`)**:
   - React 18 + Vite Progressive Web App supporting vertical webtoon and horizontal reading modes, offline caching, and service worker updates.

## Automated Diagnostics & Health Checks

Run the automated health and performance monitoring script:
```bash
python scripts/report/continuous_monitor.py
```
This script validates:
- SQLite database integrity and table row counts.
- API endpoint responsiveness and cache versioning.
- Crawler queue depths and GitHub Actions workflow status.
- Disk usage and backup snapshot freshness.
