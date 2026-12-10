PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY,
  external_id TEXT UNIQUE,
  handle TEXT NOT NULL COLLATE NOCASE UNIQUE CHECK (length(handle) BETWEEN 3 AND 40),
  role TEXT NOT NULL DEFAULT 'reader' CHECK (role IN ('reader', 'moderator', 'admin')),
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS series (
  id INTEGER PRIMARY KEY,
  source_id TEXT,
  external_id TEXT,
  slug TEXT NOT NULL COLLATE NOCASE UNIQUE CHECK (length(slug) BETWEEN 1 AND 160),
  title TEXT NOT NULL CHECK (length(title) BETWEEN 1 AND 240),
  author_name TEXT NOT NULL DEFAULT '',
  summary TEXT NOT NULL DEFAULT '' CHECK (length(summary) <= 4000),
  status TEXT NOT NULL DEFAULT 'ongoing' CHECK (status IN ('ongoing', 'completed', 'hiatus')),
  cover_key TEXT,
  cover_version TEXT,
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  published_at TEXT,
  UNIQUE (source_id, external_id)
);

CREATE TABLE IF NOT EXISTS chapters (
  id INTEGER PRIMARY KEY,
  series_id INTEGER NOT NULL REFERENCES series(id) ON DELETE CASCADE,
  source_chapter_id TEXT,
  sequence_no REAL NOT NULL CHECK (sequence_no >= 0),
  title TEXT NOT NULL DEFAULT '' CHECK (length(title) <= 240),
  language_code TEXT NOT NULL DEFAULT 'vi' CHECK (length(language_code) BETWEEN 2 AND 12),
  manifest_key TEXT,
  asset_checksum TEXT,
  page_count INTEGER NOT NULL DEFAULT 0 CHECK (page_count >= 0),
  status TEXT NOT NULL DEFAULT 'published' CHECK (status IN ('draft', 'review', 'published', 'hidden')),
  published_at TEXT,
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE (series_id, source_chapter_id),
  UNIQUE (series_id, sequence_no, language_code)
);

CREATE TABLE IF NOT EXISTS tags (
  id INTEGER PRIMARY KEY,
  slug TEXT NOT NULL COLLATE NOCASE UNIQUE CHECK (length(slug) BETWEEN 1 AND 80),
  name TEXT NOT NULL COLLATE NOCASE UNIQUE CHECK (length(name) BETWEEN 1 AND 80),
  description TEXT NOT NULL DEFAULT '' CHECK (length(description) <= 400)
);

CREATE TABLE IF NOT EXISTS series_tags (
  series_id INTEGER NOT NULL REFERENCES series(id) ON DELETE CASCADE,
  tag_id INTEGER NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
  PRIMARY KEY (series_id, tag_id)
);

CREATE TABLE IF NOT EXISTS bookmarks (
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  series_id INTEGER NOT NULL REFERENCES series(id) ON DELETE CASCADE,
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (user_id, series_id)
);

CREATE TABLE IF NOT EXISTS reading_progress (
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  series_id INTEGER NOT NULL REFERENCES series(id) ON DELETE CASCADE,
  chapter_id INTEGER REFERENCES chapters(id) ON DELETE SET NULL,
  page_no INTEGER NOT NULL DEFAULT 1 CHECK (page_no >= 1),
  updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (user_id, series_id)
);

CREATE TABLE IF NOT EXISTS comments (
  id INTEGER PRIMARY KEY,
  series_id INTEGER NOT NULL REFERENCES series(id) ON DELETE CASCADE,
  chapter_id INTEGER REFERENCES chapters(id) ON DELETE SET NULL,
  user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
  body TEXT NOT NULL CHECK (length(body) BETWEEN 1 AND 2000),
  status TEXT NOT NULL DEFAULT 'visible' CHECK (status IN ('visible', 'hidden', 'deleted')),
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS content_reports (
  id INTEGER PRIMARY KEY,
  comment_id INTEGER REFERENCES comments(id) ON DELETE SET NULL,
  series_id INTEGER REFERENCES series(id) ON DELETE SET NULL,
  reporter_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
  reason TEXT NOT NULL CHECK (length(reason) BETWEEN 1 AND 500),
  status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'reviewing', 'resolved', 'dismissed')),
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  resolved_at TEXT
);

CREATE TABLE IF NOT EXISTS series_daily_stats (
  day TEXT NOT NULL CHECK (length(day) = 10),
  series_id INTEGER NOT NULL REFERENCES series(id) ON DELETE CASCADE,
  view_count INTEGER NOT NULL DEFAULT 0 CHECK (view_count >= 0),
  unique_readers INTEGER NOT NULL DEFAULT 0 CHECK (unique_readers >= 0),
  PRIMARY KEY (day, series_id)
);

CREATE TABLE IF NOT EXISTS leaderboard_snapshots (
  period TEXT NOT NULL CHECK (period IN ('week', 'month', 'all')),
  snapshot_at TEXT NOT NULL,
  rank INTEGER NOT NULL CHECK (rank > 0),
  series_id INTEGER NOT NULL REFERENCES series(id) ON DELETE CASCADE,
  score INTEGER NOT NULL CHECK (score >= 0),
  PRIMARY KEY (period, snapshot_at, rank),
  UNIQUE (period, snapshot_at, series_id)
);

CREATE INDEX IF NOT EXISTS idx_chapters_series_sequence ON chapters(series_id, sequence_no);
CREATE INDEX IF NOT EXISTS idx_comments_series_created ON comments(series_id, created_at DESC, id DESC);
CREATE INDEX IF NOT EXISTS idx_comments_chapter_created ON comments(chapter_id, created_at DESC, id DESC);
CREATE INDEX IF NOT EXISTS idx_daily_stats_series_day ON series_daily_stats(series_id, day DESC);
CREATE INDEX IF NOT EXISTS idx_series_published ON series(published_at DESC, id DESC);
