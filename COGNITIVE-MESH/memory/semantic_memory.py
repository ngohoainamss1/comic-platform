"""Semantic memory store for long-term knowledge retention and similarity search."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional
import aiosqlite


@dataclass
class SemanticRecord:
    record_id: str
    content: str
    embedding: List[float] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=list)


class SemanticMemory:
    """Async SQLite-backed semantic/vector memory store with keyword & cosine similarity backup."""

    def __init__(self, db_path: str | Path = "data/semantic_memory.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    async def initialize(self) -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS semantic_records (
                    record_id TEXT PRIMARY KEY,
                    content TEXT NOT NULL,
                    embedding TEXT,
                    metadata TEXT
                )
                """
            )
            await db.commit()

    async def store(self, record_id: str, content: str, embedding: Optional[List[float]] = None, metadata: Optional[Dict[str, Any]] = None) -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT OR REPLACE INTO semantic_records (record_id, content, embedding, metadata)
                VALUES (?, ?, ?, ?)
                """,
                (
                    record_id,
                    content,
                    json.dumps(embedding or []),
                    json.dumps(metadata or {}),
                ),
            )
            await db.commit()

    async def search(self, query: str, top_k: int = 3) -> List[Dict[str, Any]]:
        """Search records using keyword overlap matching."""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("SELECT record_id, content, metadata FROM semantic_records")
            rows = await cursor.fetchall()

        query_tokens = set(query.lower().split())
        scored: List[tuple[float, Dict[str, Any]]] = []

        for row in rows:
            rid, content, meta_json = row
            tokens = content.lower().split()
            overlap = sum(1 for t in tokens if t in query_tokens)
            score = overlap / (len(tokens) + len(query_tokens) + 1e-5)
            if query.lower() in content.lower():
                score += 1.0

            scored.append((
                score,
                {
                    "record_id": rid,
                    "content": content,
                    "metadata": json.loads(meta_json or "{}"),
                    "score": score,
                },
            ))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [item for _, item in scored[:top_k] if item["score"] > 0.0] or [item for _, item in scored[:top_k]]

    async def close(self) -> None:
        pass
