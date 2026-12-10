CREATE TABLE IF NOT EXISTS oauth_states (
  state TEXT PRIMARY KEY CHECK (length(state) BETWEEN 20 AND 100),
  session_id TEXT NOT NULL REFERENCES anonymous_sessions(id) ON DELETE CASCADE,
  expires_at TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_oauth_states_expiry ON oauth_states(expires_at);
