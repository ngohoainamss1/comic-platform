"""
Cognitive Mesh — Episodic Memory
=================================

SQLite-backed long-term memory of task experiences.  Each *episode* records
what was attempted, which strategy was used, the outcome, and lessons learned
so that the system can recall similar past experiences when planning new tasks.

Usage::

    from memory.episodic_memory import EpisodicMemory

    em = await EpisodicMemory.create("data/episodic.db")
    episode_id = await em.store_episode(
        task_description="Summarise a research paper",
        strategy_used="map-reduce",
        outcome="success",
        lessons_learned="Chunking by section works better than fixed-size.",
        confidence=0.92,
        source_agent="planner",
    )
    similar = await em.recall("summarise a document")
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence
from uuid import uuid4

import aiosqlite


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------


@dataclass
class Episode:
    """An episodic memory record.

    Attributes:
        episode_id: Unique identifier (UUID hex).
        task_description: Natural-language description of the task.
        strategy_used: Name / description of the strategy or plan applied.
        outcome: Result category — ``"success"``, ``"partial"``, or ``"failure"``.
        lessons_learned: Free-text insights from this experience.
        confidence: Confidence score in [0, 1].
        source_agent: ID of the agent that produced this episode.
        metadata: Arbitrary JSON-safe metadata (e.g. token counts, latency).
        created_at: ISO-8601 UTC timestamp.
    """

    task_description: str
    strategy_used: str
    outcome: str
    lessons_learned: str
    confidence: float
    source_agent: str = "system"
    episode_id: str = field(default_factory=lambda: uuid4().hex)
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    # -- Validation -----------------------------------------------------------

    _VALID_OUTCOMES = {"success", "partial", "failure"}

    def validate(self) -> list[str]:
        """Return a list of validation error strings (empty = valid)."""
        errors: list[str] = []
        if not self.task_description.strip():
            errors.append("task_description must not be empty")
        if not self.strategy_used.strip():
            errors.append("strategy_used must not be empty")
        if self.outcome not in self._VALID_OUTCOMES:
            errors.append(
                f"outcome must be one of {self._VALID_OUTCOMES!r}, got {self.outcome!r}"
            )
        if not 0.0 <= self.confidence <= 1.0:
            errors.append(f"confidence must be in [0, 1], got {self.confidence}")
        return errors


# ---------------------------------------------------------------------------
# Episodic Memory Store
# ---------------------------------------------------------------------------

_CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS episodes (
    episode_id      TEXT PRIMARY KEY,
    task_description TEXT NOT NULL,
    strategy_used   TEXT NOT NULL,
    outcome         TEXT NOT NULL CHECK(outcome IN ('success', 'partial', 'failure')),
    lessons_learned TEXT NOT NULL DEFAULT '',
    confidence      REAL NOT NULL CHECK(confidence >= 0 AND confidence <= 1),
    source_agent    TEXT NOT NULL DEFAULT 'system',
    metadata        TEXT NOT NULL DEFAULT '{}',
    created_at      TEXT NOT NULL
);
"""

_CREATE_INDEX_SQL = """
CREATE INDEX IF NOT EXISTS idx_episodes_outcome ON episodes(outcome);
"""


class EpisodicMemory:
    """Async SQLite-backed episodic memory.

    Use the :meth:`create` classmethod to instantiate (ensures the schema
    exists before any operations).

    Args:
        db_path: Path to the SQLite database file.
    """

    def __init__(self, db_path: str | Path) -> None:
        self._db_path = Path(db_path)
        self._db: aiosqlite.Connection | None = None

    @classmethod
    async def create(cls, db_path: str | Path) -> EpisodicMemory:
        """Factory that creates the instance **and** initialises the schema.

        Args:
            db_path: Path to the SQLite file (created if absent).

        Returns:
            Ready-to-use :class:`EpisodicMemory`.
        """
        instance = cls(db_path)
        await instance._ensure_db()
        return instance

    # -- Connection management ------------------------------------------------

    async def _ensure_db(self) -> aiosqlite.Connection:
        """Open (or reuse) a connection and ensure the schema exists."""
        if self._db is None:
            self._db_path.parent.mkdir(parents=True, exist_ok=True)
            self._db = await aiosqlite.connect(str(self._db_path))
            self._db.row_factory = aiosqlite.Row
            await self._db.execute("PRAGMA journal_mode=WAL;")
            await self._db.execute(_CREATE_TABLE_SQL)
            await self._db.execute(_CREATE_INDEX_SQL)
            await self._db.commit()
        return self._db

    async def close(self) -> None:
        """Close the database connection."""
        if self._db is not None:
            await self._db.close()
            self._db = None

    # -- Store ----------------------------------------------------------------

    async def store_episode(
        self,
        task_description: str,
        strategy_used: str,
        outcome: str,
        lessons_learned: str = "",
        confidence: float = 0.5,
        source_agent: str = "system",
        metadata: dict[str, Any] | None = None,
    ) -> str:
        """Validate and persist a new episode.

        Args:
            task_description: What task was performed.
            strategy_used: The plan / approach taken.
            outcome: ``"success"``, ``"partial"``, or ``"failure"``.
            lessons_learned: Free-text takeaways.
            confidence: Confidence in [0, 1].
            source_agent: Agent that generated the episode.
            metadata: Optional extra data.

        Returns:
            The ``episode_id`` of the stored episode.

        Raises:
            ValueError: If the episode fails validation.
        """
        episode = Episode(
            task_description=task_description,
            strategy_used=strategy_used,
            outcome=outcome,
            lessons_learned=lessons_learned,
            confidence=confidence,
            source_agent=source_agent,
            metadata=metadata or {},
        )
        errors = episode.validate()
        if errors:
            raise ValueError(f"Episode validation failed: {'; '.join(errors)}")

        db = await self._ensure_db()
        await db.execute(
            """
            INSERT INTO episodes
                (episode_id, task_description, strategy_used, outcome,
                 lessons_learned, confidence, source_agent, metadata, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                episode.episode_id,
                episode.task_description,
                episode.strategy_used,
                episode.outcome,
                episode.lessons_learned,
                episode.confidence,
                episode.source_agent,
                json.dumps(episode.metadata),
                episode.created_at,
            ),
        )
        await db.commit()
        return episode.episode_id

    # -- Recall ---------------------------------------------------------------

    async def recall(
        self,
        query: str,
        *,
        top_k: int = 5,
        min_confidence: float = 0.0,
        outcome_filter: str | None = None,
    ) -> list[Episode]:
        """Retrieve episodes similar to *query* using keyword matching.

        Similarity is measured by counting the number of query keywords
        that appear in ``task_description`` or ``lessons_learned``.  This is a
        simple baseline; a vector-search backend can be swapped in later.

        Args:
            query: Natural-language query.
            top_k: Maximum number of episodes to return.
            min_confidence: Minimum confidence threshold.
            outcome_filter: If set, only return episodes with this outcome.

        Returns:
            List of :class:`Episode` sorted by relevance (descending).
        """
        db = await self._ensure_db()

        # Build SQL with optional filters
        conditions = ["confidence >= ?"]
        params: list[Any] = [min_confidence]
        if outcome_filter:
            conditions.append("outcome = ?")
            params.append(outcome_filter)

        where_clause = " AND ".join(conditions)
        cursor = await db.execute(
            f"SELECT * FROM episodes WHERE {where_clause} ORDER BY created_at DESC",
            params,
        )
        rows = await cursor.fetchall()

        # Keyword scoring
        keywords = _extract_keywords(query)
        scored: list[tuple[float, Episode]] = []
        for row in rows:
            episode = _row_to_episode(row)
            score = _keyword_score(
                keywords,
                episode.task_description + " " + episode.lessons_learned,
            )
            if score > 0:
                scored.append((score, episode))

        scored.sort(key=lambda t: t[0], reverse=True)
        return [ep for _, ep in scored[:top_k]]

    async def get_episode(self, episode_id: str) -> Episode | None:
        """Fetch a single episode by ID.

        Args:
            episode_id: The episode's unique identifier.

        Returns:
            The :class:`Episode`, or ``None`` if not found.
        """
        db = await self._ensure_db()
        cursor = await db.execute(
            "SELECT * FROM episodes WHERE episode_id = ?", (episode_id,)
        )
        row = await cursor.fetchone()
        return _row_to_episode(row) if row else None

    async def list_episodes(
        self,
        *,
        limit: int = 50,
        offset: int = 0,
        outcome_filter: str | None = None,
    ) -> list[Episode]:
        """List episodes with pagination.

        Args:
            limit: Max number of episodes.
            offset: Pagination offset.
            outcome_filter: Optional outcome filter.

        Returns:
            List of :class:`Episode`.
        """
        db = await self._ensure_db()
        if outcome_filter:
            cursor = await db.execute(
                "SELECT * FROM episodes WHERE outcome = ? "
                "ORDER BY created_at DESC LIMIT ? OFFSET ?",
                (outcome_filter, limit, offset),
            )
        else:
            cursor = await db.execute(
                "SELECT * FROM episodes ORDER BY created_at DESC LIMIT ? OFFSET ?",
                (limit, offset),
            )
        rows = await cursor.fetchall()
        return [_row_to_episode(r) for r in rows]

    async def count(self) -> int:
        """Return the total number of stored episodes."""
        db = await self._ensure_db()
        cursor = await db.execute("SELECT COUNT(*) FROM episodes")
        row = await cursor.fetchone()
        return row[0] if row else 0


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_STOP_WORDS = frozenset(
    "a an the is are was were be been being have has had do does did "
    "will would shall should may might can could of in to for on with "
    "at by from as into about between through during and but or nor "
    "not so yet both either neither each every all any few more most "
    "other some such no only same than too very it its i me my we our".split()
)


def _extract_keywords(text: str) -> list[str]:
    """Tokenise *text* into lowercase keywords, stripping stop words."""
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    return [t for t in tokens if t not in _STOP_WORDS and len(t) > 2]


def _keyword_score(keywords: list[str], text: str) -> float:
    """Count the fraction of *keywords* found in *text*."""
    if not keywords:
        return 0.0
    text_lower = text.lower()
    hits = sum(1 for kw in keywords if kw in text_lower)
    return hits / len(keywords)


def _row_to_episode(row: aiosqlite.Row) -> Episode:
    """Convert a database row to an :class:`Episode`."""
    return Episode(
        episode_id=row["episode_id"],
        task_description=row["task_description"],
        strategy_used=row["strategy_used"],
        outcome=row["outcome"],
        lessons_learned=row["lessons_learned"],
        confidence=row["confidence"],
        source_agent=row["source_agent"],
        metadata=json.loads(row["metadata"]) if row["metadata"] else {},
        created_at=row["created_at"],
    )
