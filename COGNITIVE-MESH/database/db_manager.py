"""
Cognitive Mesh — Database Manager
==================================

Centralised async SQLite manager that owns the schema, handles migrations,
and provides a connection-pool-like interface via :mod:`aiosqlite`.

Usage::

    from database.db_manager import DatabaseManager

    db = await DatabaseManager.create("data/cognitive_mesh.db")
    await db.execute("INSERT INTO tasks ...", params)
    rows = await db.fetch_all("SELECT * FROM tasks")
    await db.close()

Tables managed:
    - **tasks**: High-level task records.
    - **agent_results**: Per-agent outputs for a task.
    - **memories**: Key-value scratchpad entries.
    - **metrics**: Periodic metrics snapshots.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

import aiosqlite

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Schema definitions  (version → list of SQL statements)
# ---------------------------------------------------------------------------

_SCHEMA_V1: list[str] = [
    # -- tasks ----------------------------------------------------------------
    """
    CREATE TABLE IF NOT EXISTS tasks (
        task_id         TEXT PRIMARY KEY,
        description     TEXT NOT NULL,
        status          TEXT NOT NULL DEFAULT 'pending'
                            CHECK(status IN ('pending','running','success','failure','cancelled')),
        strategy        TEXT NOT NULL DEFAULT '',
        result_summary  TEXT NOT NULL DEFAULT '',
        confidence      REAL DEFAULT NULL,
        created_at      TEXT NOT NULL,
        updated_at      TEXT NOT NULL,
        metadata        TEXT NOT NULL DEFAULT '{}'
    );
    """,
    "CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);",

    # -- agent_results --------------------------------------------------------
    """
    CREATE TABLE IF NOT EXISTS agent_results (
        result_id   TEXT PRIMARY KEY,
        task_id     TEXT NOT NULL REFERENCES tasks(task_id) ON DELETE CASCADE,
        agent_id    TEXT NOT NULL,
        role        TEXT NOT NULL DEFAULT 'worker',
        content     TEXT NOT NULL DEFAULT '',
        confidence  REAL DEFAULT NULL,
        tokens_used INTEGER DEFAULT 0,
        latency_s   REAL DEFAULT 0.0,
        created_at  TEXT NOT NULL,
        metadata    TEXT NOT NULL DEFAULT '{}'
    );
    """,
    "CREATE INDEX IF NOT EXISTS idx_agent_results_task ON agent_results(task_id);",

    # -- memories (KV scratchpad) ---------------------------------------------
    """
    CREATE TABLE IF NOT EXISTS memories (
        memory_id   TEXT PRIMARY KEY,
        namespace   TEXT NOT NULL DEFAULT 'default',
        key         TEXT NOT NULL,
        value       TEXT NOT NULL,
        created_at  TEXT NOT NULL,
        expires_at  TEXT DEFAULT NULL,
        UNIQUE(namespace, key)
    );
    """,

    # -- metrics snapshots ----------------------------------------------------
    """
    CREATE TABLE IF NOT EXISTS metrics (
        snapshot_id TEXT PRIMARY KEY,
        data        TEXT NOT NULL,
        created_at  TEXT NOT NULL
    );
    """,

    # -- schema version tracker -----------------------------------------------
    """
    CREATE TABLE IF NOT EXISTS schema_version (
        version INTEGER PRIMARY KEY,
        applied_at TEXT NOT NULL
    );
    """,
]

_MIGRATIONS: dict[int, list[str]] = {
    1: _SCHEMA_V1,
    # Future migrations go here as 2: [...], 3: [...] etc.
}

_CURRENT_VERSION = max(_MIGRATIONS.keys())


# ---------------------------------------------------------------------------
# DatabaseManager
# ---------------------------------------------------------------------------


class DatabaseManager:
    """Async SQLite database manager with schema migration support.

    Do **not** instantiate directly — use :meth:`create`.

    Parameters:
        db_path: Filesystem path to the SQLite file.
        pool_size: Maximum number of concurrent connections (simulated via
            a semaphore; ``aiosqlite`` itself uses one connection per
            :class:`aiosqlite.Connection`).
    """

    def __init__(self, db_path: str | Path, pool_size: int = 5) -> None:
        self._db_path = Path(db_path)
        self._pool_size = pool_size
        self._conn: aiosqlite.Connection | None = None
        self._semaphore: __import__("asyncio").Semaphore | None = None

    @classmethod
    async def create(
        cls, db_path: str | Path, pool_size: int = 5
    ) -> DatabaseManager:
        """Create the manager and run any pending schema migrations.

        Args:
            db_path: Path to the SQLite file (created if missing).
            pool_size: Max concurrent queries.

        Returns:
            A ready-to-use :class:`DatabaseManager`.
        """
        import asyncio

        mgr = cls(db_path, pool_size)
        mgr._semaphore = asyncio.Semaphore(pool_size)
        await mgr._connect()
        await mgr._migrate()
        return mgr

    # -- Connection management ------------------------------------------------

    async def _connect(self) -> aiosqlite.Connection:
        """Open (or reuse) the database connection."""
        if self._conn is None:
            self._db_path.parent.mkdir(parents=True, exist_ok=True)
            self._conn = await aiosqlite.connect(str(self._db_path))
            self._conn.row_factory = aiosqlite.Row
            await self._conn.execute("PRAGMA journal_mode=WAL;")
            await self._conn.execute("PRAGMA foreign_keys=ON;")
            logger.info("Database connected: %s", self._db_path)
        return self._conn

    async def close(self) -> None:
        """Close the underlying connection."""
        if self._conn is not None:
            await self._conn.close()
            self._conn = None
            logger.info("Database connection closed.")

    # -- Migration engine -----------------------------------------------------

    async def _get_version(self) -> int:
        """Return the current schema version (0 if uninitialised)."""
        assert self._conn is not None
        try:
            cursor = await self._conn.execute(
                "SELECT MAX(version) FROM schema_version"
            )
            row = await cursor.fetchone()
            return row[0] if row and row[0] is not None else 0
        except aiosqlite.OperationalError:
            # Table doesn't exist yet → version 0
            return 0

    async def _migrate(self) -> None:
        """Apply all pending migrations sequentially."""
        assert self._conn is not None
        current = await self._get_version()
        if current >= _CURRENT_VERSION:
            logger.debug("Schema up to date (v%d).", current)
            return

        for version in range(current + 1, _CURRENT_VERSION + 1):
            stmts = _MIGRATIONS.get(version, [])
            logger.info("Applying migration v%d (%d statements)…", version, len(stmts))
            for sql in stmts:
                await self._conn.execute(sql)
            await self._conn.execute(
                "INSERT OR REPLACE INTO schema_version (version, applied_at) VALUES (?, ?)",
                (version, datetime.now(timezone.utc).isoformat()),
            )
            await self._conn.commit()
            logger.info("Migration v%d applied.", version)

    # -- Query API ------------------------------------------------------------

    async def execute(
        self, sql: str, params: Sequence[Any] = ()
    ) -> aiosqlite.Cursor:
        """Execute a single SQL statement with optional parameters.

        Args:
            sql: SQL query string with ``?`` placeholders.
            params: Positional parameters.

        Returns:
            The :class:`aiosqlite.Cursor` from the execution.
        """
        assert self._semaphore is not None
        async with self._semaphore:
            conn = await self._connect()
            cursor = await conn.execute(sql, params)
            await conn.commit()
            return cursor

    async def execute_many(
        self, sql: str, params_seq: Sequence[Sequence[Any]]
    ) -> None:
        """Execute a statement against many parameter sets.

        Args:
            sql: SQL query string.
            params_seq: Iterable of parameter tuples.
        """
        assert self._semaphore is not None
        async with self._semaphore:
            conn = await self._connect()
            await conn.executemany(sql, params_seq)
            await conn.commit()

    async def fetch_one(
        self, sql: str, params: Sequence[Any] = ()
    ) -> aiosqlite.Row | None:
        """Execute a query and return the first row.

        Args:
            sql: SELECT query.
            params: Positional parameters.

        Returns:
            A :class:`aiosqlite.Row` or ``None``.
        """
        assert self._semaphore is not None
        async with self._semaphore:
            conn = await self._connect()
            cursor = await conn.execute(sql, params)
            return await cursor.fetchone()

    async def fetch_all(
        self, sql: str, params: Sequence[Any] = ()
    ) -> list[aiosqlite.Row]:
        """Execute a query and return all rows.

        Args:
            sql: SELECT query.
            params: Positional parameters.

        Returns:
            List of :class:`aiosqlite.Row`.
        """
        assert self._semaphore is not None
        async with self._semaphore:
            conn = await self._connect()
            cursor = await conn.execute(sql, params)
            return await cursor.fetchall()

    async def table_exists(self, table_name: str) -> bool:
        """Check whether a table exists in the database.

        Args:
            table_name: Name of the table.

        Returns:
            ``True`` if the table exists.
        """
        row = await self.fetch_one(
            "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
            (table_name,),
        )
        return row is not None

    async def get_schema_version(self) -> int:
        """Public accessor for the current schema version.

        Returns:
            Integer version number (0 if not initialised).
        """
        return await self._get_version()

    # -- Convenience helpers --------------------------------------------------

    async def store_metric_snapshot(self, data: dict[str, Any]) -> str:
        """Persist a metrics snapshot.

        Args:
            data: Serialisable metrics dict (from :class:`MetricsCollector`).

        Returns:
            The ``snapshot_id``.
        """
        from uuid import uuid4

        snapshot_id = uuid4().hex
        await self.execute(
            "INSERT INTO metrics (snapshot_id, data, created_at) VALUES (?, ?, ?)",
            (snapshot_id, json.dumps(data), datetime.now(timezone.utc).isoformat()),
        )
        return snapshot_id

    # -- Dunder ---------------------------------------------------------------

    def __repr__(self) -> str:
        return f"DatabaseManager(path={self._db_path!r}, pool_size={self._pool_size})"
