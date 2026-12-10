CREATE TABLE IF NOT EXISTS anonymous_sessions (
  id TEXT PRIMARY KEY CHECK (length(id) BETWEEN 20 AND 100),
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  expires_at TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_anonymous_sessions_expiry ON anonymous_sessions(expires_at);
