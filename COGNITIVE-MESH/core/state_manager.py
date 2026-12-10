"""
Central state management with SQLite persistence.

Provides TaskState and AgentResult dataclasses, plus a StateManager
that persists every state mutation to an aiosqlite database so that
tasks can be checkpointed and resumed across process restarts.
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

import aiosqlite
import structlog

logger = structlog.get_logger(__name__)


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class TaskStatus(str, Enum):
    """Lifecycle states of a task."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class AgentResult:
    """Captures the output of a single agent execution."""

    agent_id: str
    role: str
    output: str
    confidence: float = 0.0
    evidence: List[str] = field(default_factory=list)
    sources: List[str] = field(default_factory=list)
    tokens_used: int = 0
    latency_ms: float = 0.0
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    # -- serialisation helpers ------------------------------------------------

    def to_dict(self) -> Dict[str, Any]:
        """Serialise to a plain dict suitable for JSON encoding."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AgentResult":
        """Deserialise from a plain dict."""
        return cls(**data)


@dataclass
class TaskState:
    """Full lifecycle state of a cognitive-mesh task."""

    task_id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    status: TaskStatus = TaskStatus.PENDING
    input: str = ""
    plan: Optional[Dict[str, Any]] = None
    agent_results: Dict[str, AgentResult] = field(default_factory=dict)
    debates: List[Dict[str, Any]] = field(default_factory=list)
    verification_results: List[Dict[str, Any]] = field(default_factory=list)
    final_output: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    updated_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    error: Optional[str] = None

    # -- helpers --------------------------------------------------------------

    def touch(self) -> None:
        """Update the *updated_at* timestamp to *now*."""
        self.updated_at = datetime.now(timezone.utc).isoformat()

    def to_dict(self) -> Dict[str, Any]:
        """Serialise the entire state to a JSON-safe dict."""
        d = asdict(self)
        d["status"] = self.status.value
        # agent_results values are already dicts via asdict
        return d

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TaskState":
        """Deserialise from a dict (e.g. loaded from DB)."""
        data = dict(data)  # shallow copy
        data["status"] = TaskStatus(data.get("status", "pending"))
        raw_results = data.get("agent_results") or {}
        data["agent_results"] = {
            k: AgentResult.from_dict(v) if isinstance(v, dict) else v
            for k, v in raw_results.items()
        }
        return cls(**data)


# ---------------------------------------------------------------------------
# State Manager
# ---------------------------------------------------------------------------

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS task_states (
    task_id    TEXT PRIMARY KEY,
    status     TEXT NOT NULL DEFAULT 'pending',
    data       TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_task_status ON task_states(status);
CREATE INDEX IF NOT EXISTS idx_task_updated ON task_states(updated_at);
"""


class StateManager:
    """Async SQLite-backed state persistence layer.

    Usage::

        sm = StateManager(db_path="data/cognitive_mesh.db")
        await sm.initialize()
        await sm.save_state(task_state)
        loaded = await sm.load_state("abc123")
        await sm.close()
    """

    
    def create_task_state(self, request: str) -> TaskState:
        """Convenience helper to instantiate a TaskState."""
        return TaskState(input=request)

    def __init__(self, db_path: str | Path = "data/cognitive_mesh.db") -> None:
        self._db_path = Path(db_path)
        self._db: Optional[aiosqlite.Connection] = None
        self._log = logger.bind(component="StateManager")

    # -- lifecycle ------------------------------------------------------------

    async def initialize(self) -> None:
        """Open (or create) the database and ensure the schema exists."""
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._db = await aiosqlite.connect(str(self._db_path))
        self._db.row_factory = aiosqlite.Row
        await self._db.executescript(_SCHEMA_SQL)
        await self._db.commit()
        self._log.info("state_manager.initialized", db_path=str(self._db_path))

    async def close(self) -> None:
        """Flush and close the database connection."""
        if self._db:
            await self._db.close()
            self._db = None
            self._log.info("state_manager.closed")

    def _ensure_db(self) -> aiosqlite.Connection:
        if self._db is None:
            raise RuntimeError("StateManager not initialised – call initialize() first")
        return self._db

    # -- CRUD -----------------------------------------------------------------

    async def save_state(self, state: TaskState) -> None:
        """Insert or replace the full task state."""
        db = self._ensure_db()
        state.touch()
        data_json = json.dumps(state.to_dict(), default=str)
        await db.execute(
            """
            INSERT OR REPLACE INTO task_states (task_id, status, data, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (state.task_id, state.status.value, data_json, state.created_at, state.updated_at),
        )
        await db.commit()
        self._log.debug("state.saved", task_id=state.task_id, status=state.status.value)

    async def load_state(self, task_id: str) -> Optional[TaskState]:
        """Load a single task state by its ID.  Returns *None* if not found."""
        db = self._ensure_db()
        cursor = await db.execute(
            "SELECT data FROM task_states WHERE task_id = ?", (task_id,)
        )
        row = await cursor.fetchone()
        if row is None:
            self._log.debug("state.not_found", task_id=task_id)
            return None
        data = json.loads(row["data"])
        return TaskState.from_dict(data)

    async def update_state(
        self,
        task_id: str,
        *,
        status: Optional[TaskStatus] = None,
        agent_result: Optional[AgentResult] = None,
        debate: Optional[Dict[str, Any]] = None,
        verification: Optional[Dict[str, Any]] = None,
        final_output: Optional[str] = None,
        error: Optional[str] = None,
        metadata_patch: Optional[Dict[str, Any]] = None,
        plan: Optional[Dict[str, Any]] = None,
    ) -> TaskState:
        """Apply incremental updates to an existing task state.

        Loads the current state, applies the requested mutations, saves it
        back, and returns the updated state.

        Raises:
            KeyError: if *task_id* does not exist.
        """
        state = await self.load_state(task_id)
        if state is None:
            raise KeyError(f"Task {task_id!r} not found")

        if status is not None:
            state.status = status
        if plan is not None:
            state.plan = plan
        if agent_result is not None:
            state.agent_results[agent_result.agent_id] = agent_result
        if debate is not None:
            state.debates.append(debate)
        if verification is not None:
            state.verification_results.append(verification)
        if final_output is not None:
            state.final_output = final_output
        if error is not None:
            state.error = error
        if metadata_patch:
            state.metadata.update(metadata_patch)

        await self.save_state(state)
        return state

    async def list_tasks(
        self,
        *,
        status: Optional[TaskStatus] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> List[TaskState]:
        """List task states, optionally filtered by status."""
        db = self._ensure_db()
        if status is not None:
            cursor = await db.execute(
                "SELECT data FROM task_states WHERE status = ? ORDER BY updated_at DESC LIMIT ? OFFSET ?",
                (status.value, limit, offset),
            )
        else:
            cursor = await db.execute(
                "SELECT data FROM task_states ORDER BY updated_at DESC LIMIT ? OFFSET ?",
                (limit, offset),
            )
        rows = await cursor.fetchall()
        return [TaskState.from_dict(json.loads(r["data"])) for r in rows]

    # -- checkpoint helpers ---------------------------------------------------

    async def checkpoint(self, state: TaskState) -> str:
        """Create a checkpoint snapshot of the state.  Returns the task_id."""
        state.metadata["checkpoint_at"] = datetime.now(timezone.utc).isoformat()
        await self.save_state(state)
        self._log.info("state.checkpointed", task_id=state.task_id)
        return state.task_id

    async def resume(self, task_id: str) -> TaskState:
        """Resume a task from its last checkpoint.

        Raises:
            KeyError: if *task_id* does not exist.
        """
        state = await self.load_state(task_id)
        if state is None:
            raise KeyError(f"Cannot resume – task {task_id!r} not found")
        state.metadata["resumed_at"] = datetime.now(timezone.utc).isoformat()
        if state.status == TaskStatus.FAILED:
            state.status = TaskStatus.PENDING
            state.error = None
        self._log.info("state.resumed", task_id=state.task_id, status=state.status.value)
        await self.save_state(state)
        return state
