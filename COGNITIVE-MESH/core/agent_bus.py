"""
Inter-Agent Communication Bus (`agent_bus.py`).
Enables multiple independent Antigravity CLI (agy) tabs/instances to communicate,
broadcast messages, share state, and coordinate tasks via a local SQLite / JSON message queue.
"""

from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, List, Optional


class AgentMessageBus:
    """A lightweight shared message bus for multi-agent communication across terminal tabs."""

    def __init__(self, db_path: str | Path = "./COGNITIVE-MESH/data/agent_bus.db") -> None:
        self.db_path = Path(db_path).resolve()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sender TEXT NOT NULL,
                    recipient TEXT NOT NULL,
                    content TEXT NOT NULL,
                    timestamp REAL NOT NULL,
                    read INTEGER DEFAULT 0
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS shared_state (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    updated_at REAL NOT NULL
                )
            """)
            conn.commit()

    def send_message(self, sender: str, recipient: str, content: str) -> int:
        """Send a message from one agent to another (or 'broadcast')."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                "INSERT INTO messages (sender, recipient, content, timestamp, read) VALUES (?, ?, ?, ?, 0)",
                (sender, recipient, content, time.time())
            )
            conn.commit()
            return cursor.lastrowid

    def get_messages(self, agent_name: str, mark_as_read: bool = True) -> List[Dict[str, Any]]:
        """Retrieve unread messages for a specific agent (or broadcasts to 'all')."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(
                "SELECT id, sender, recipient, content, timestamp FROM messages WHERE (recipient = ? OR recipient = 'all') AND read = 0 ORDER BY timestamp ASC",
                (agent_name,)
            )
            rows = cursor.fetchall()
            messages = [dict(row) for row in rows]

            if mark_as_read and messages:
                ids = [m["id"] for m in messages]
                conn.executemany("UPDATE messages SET read = 1 WHERE id = ?", [(i,) for i in ids])
                conn.commit()

            return messages

    def set_state(self, key: str, value: Any) -> None:
        """Store shared state across agent tabs."""
        with sqlite3.connect(self.db_path, timeout=10.0) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO shared_state (key, value, updated_at) VALUES (?, ?, ?)",
                (key, json.dumps(value), time.time())
            )
            conn.commit()

    def get_state(self, key: str) -> Optional[Any]:
        """Retrieve shared state."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("SELECT value FROM shared_state WHERE key = ?", (key,))
            row = cursor.fetchone()
            return json.loads(row[0]) if row else None
