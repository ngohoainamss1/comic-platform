"""Skill and procedural memory storage for reusable agent workflows and prompt templates."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional
import aiosqlite


@dataclass
class Skill:
    skill_id: str
    name: str
    description: str
    steps: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


class SkillMemory:
    """Stores and retrieves reusable agent skills and procedures."""

    def __init__(self, db_path: str | Path = "data/skill_memory.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    async def initialize(self) -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS skills (
                    skill_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    description TEXT,
                    steps TEXT,
                    metadata TEXT
                )
                """
            )
            await db.commit()

    async def save_skill(self, skill: Skill) -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT OR REPLACE INTO skills (skill_id, name, description, steps, metadata)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    skill.skill_id,
                    skill.name,
                    skill.description,
                    json.dumps(skill.steps),
                    json.dumps(skill.metadata),
                ),
            )
            await db.commit()

    async def get_skill(self, skill_id: str) -> Optional[Skill]:
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "SELECT skill_id, name, description, steps, metadata FROM skills WHERE skill_id = ?",
                (skill_id,),
            )
            row = await cursor.fetchone()
            if not row:
                return None
            sid, name, desc, steps_json, meta_json = row
            return Skill(
                skill_id=sid,
                name=name,
                description=desc,
                steps=json.loads(steps_json or "[]"),
                metadata=json.loads(meta_json or "{}"),
            )

    async def list_skills(self) -> List[Skill]:
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("SELECT skill_id, name, description, steps, metadata FROM skills")
            rows = await cursor.fetchall()
            skills = []
            for row in rows:
                sid, name, desc, steps_json, meta_json = row
                skills.append(
                    Skill(
                        skill_id=sid,
                        name=name,
                        description=desc,
                        steps=json.loads(steps_json or "[]"),
                        metadata=json.loads(meta_json or "{}"),
                    )
                )
            return skills

    async def close(self) -> None:
        pass
