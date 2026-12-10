# Specification: Nebula Comics MVP & CMS

## 1. Overview & Goals
Nebula Comics is a high-performance web comic reading platform and admin CMS designed for mobile-first users and operators.
- **Frontend**: Multi-page static web application (`index.html`, `catalog.html`, `leaderboard.html`, `history.html`, `bookmarks.html`, `about.html`, `policy.html`, `admin.html`) styled with modern dark-theme glassmorphism and smooth responsive design.
- **Backend**: Cloudflare Workers (`backend/worker.js`) with read/write API contracts for public catalog, bookmarks, reading progress, comments, reports, and admin CMS actions.
- **Database**: Cloudflare D1 (Serverless SQLite) with migrations (`0001_initial.sql`, `0002_anonymous_sessions.sql`, `0003_google_oauth.sql`, `0004_imported_feed.sql`).
- **Storage**: Cloudflare R2 object storage for manga cover and page asset bundles.

## 2. Core Requirements & User Stories
- **Readers**:
  - Browse home feed (featured rail, new grid, rankings, comments).
  - Search and filter catalog by multiple genres with real-time genre search and A-Z index.
  - Immersive reader modal with 8+ illustrated pages per chapter, chapter selection, progress tracking, and bookmarking (`localStorage` + D1 sync).
  - Age verification gate (18+) with local persistence.
- **Administrators (Admin CMS)**:
  - Secure Admin Dashboard (`admin.html`) with role verification (`role === 'admin'`).
  - Series Management (CRUD operations with multiple genres selection and cover gradient/image customization, persisted in `localStorage` & D1).
  - Chapter Management (add chapters, manage page assets).
  - Web Scraper & Import Tool (simulate/execute secure feed import into D1 & R2).
  - System Moderation & Settings.

## 3. Technical Constraints & Principles (Spec Kit Constitution)
- **Zero-Build Frontend**: Pure HTML/CSS/JS without heavy build tooling or runtime dependencies for maximum speed and simplicity.
- **Offline-First & Local Storage Robustness**: Fallbacks and persistent state ensure zero data loss on browser refresh (`F5`).
- **Idempotent Data Operations**: Database migrations and API writes follow idempotent upsert principles.
- **Security**: Strict CORS headers with credentials, path validation, and role-based access control (RBAC).
