# Technical Plan: Nebula Comics MVP & CMS

## 1. Architecture & Component Layering
- **Frontend Layer**: Multi-page HTML architecture sharing CSS design tokens (`styles.css`, `extras.css`) and shared state logic (`app.js`).
- **Backend Layer**: Cloudflare Workers (`backend/worker.js`) handling REST API routes for catalog, reading progress, comments, and admin mutations.
- **Database Layer**: Cloudflare D1 (SQLite) with structured tables and foreign key cascade rules (`ON DELETE CASCADE`).
- **Storage Layer**: Cloudflare R2 object storage for secure asset distribution.

## 2. Constitution Check
- **I. Architectural Discipline**: Clean separation between static assets and edge worker business logic.
- **II. Test-Backed Change**: Idempotent SQL migrations and robust error handling.
- **III. UX Consistency**: Unified rich dark-theme UI, responsive grid systems, and accessible keyboard/touch controls.
- **IV. Offline-First & Performance**: Zero-build frontend, lazy network loading, and resilient local storage persistence.
- **V. Security & Dependencies**: Strict origin-checked CORS headers, role-based access control (RBAC), and zero heavy runtime dependencies.

## 3. Implementation Tasks & Convergence
- **Phase 1 (Frontend Core)**: Multi-page setup, smart genre filtering, immersive reader with 8+ pages per chapter.
- **Phase 2 (Backend & Database)**: Worker API routing, D1 migrations (`0001` to `0004`), secure OAuth / session handling.
- **Phase 3 (Admin CMS)**: Interactive Admin Dashboard (`admin.html`) with series CRUD, multiple genres, cover gradient/image customization, and web scraper tool.
- **Phase 4 (Convergence)**: Fully deployed on Cloudflare Pages & Workers (`https://nebula-comics.pages.dev`).
