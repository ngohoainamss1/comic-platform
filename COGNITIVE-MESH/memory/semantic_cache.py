"""
Semantic Caching Layer for Cognitive Mesh.
Caches query responses to eliminate redundant LLM calls and reduce latency/token cost.
Upgraded with high-performance vector distance scoring, connection pooling, and indexing.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import aiosqlite
import math
import struct


class SemanticCache:
    """Async SQLite-backed semantic cache with optimized vector similarity matching and connection pooling."""

    def __init__(self, db_path: str | Path = "data/semantic_cache.db", ttl_seconds: int = 86400, similarity_threshold: float = 0.92) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.ttl = ttl_seconds
        self.similarity_threshold = similarity_threshold
        self._db_conn: Optional[aiosqlite.Connection] = None

    async def _get_conn(self) -> aiosqlite.Connection:
        if self._db_conn is None:
            self._db_conn = await aiosqlite.connect(self.db_path)
            await self._db_conn.execute("PRAGMA journal_mode=WAL;")
            await self._db_conn.execute("PRAGMA synchronous=NORMAL;")
        return self._db_conn

    async def initialize(self) -> None:
        db = await self._get_conn()
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS semantic_cache (
                query_hash TEXT PRIMARY KEY,
                query_text TEXT NOT NULL,
                embedding BLOB,
                norm REAL DEFAULT 1.0,
                response_json TEXT NOT NULL,
                created_at REAL NOT NULL
            )
            """
        )
        try:
            await db.execute("ALTER TABLE semantic_cache ADD COLUMN embedding BLOB")
        except Exception:
            pass
        try:
            await db.execute("ALTER TABLE semantic_cache ADD COLUMN norm REAL DEFAULT 1.0")
        except Exception:
            pass
        await db.execute(
            "CREATE INDEX IF NOT EXISTS idx_semantic_cache_created ON semantic_cache(created_at)"
        )
        await db.commit()

    async def close(self) -> None:
        if self._db_conn is not None:
            await self._db_conn.close()
            self._db_conn = None

    @staticmethod
    def _hash_query(query: str) -> str:
        import hashlib
        return hashlib.sha256(query.strip().lower().encode("utf-8")).hexdigest()

    @staticmethod
    def _pack_vector(vector: List[float]) -> Tuple[bytes, float]:
        """Pack float vector into binary blob and compute its L2 norm for fast cosine distance."""
        norm = math.sqrt(sum(v * v for v in vector))
        if norm == 0.0:
            norm = 1e-12
        blob = struct.pack(f"_{len(vector)}f", *vector)
        return blob, norm

    @staticmethod
    def _unpack_vector(blob: bytes) -> List[float]:
        count = len(blob) // 4
        return list(struct.unpack(f"_{count}f", blob))

    @staticmethod
    def _cosine_similarity(vec_a: List[float], norm_a: float, vec_b: List[float], norm_b: float) -> float:
        """Compute cosine similarity efficiently using precalculated norms."""
        dot_product = sum(a * b for a, b in zip(vec_a, vec_b))
        return dot_product / (norm_a * norm_b)

    async def get(self, query: str, embedding: Optional[List[float]] = None) -> Optional[Dict[str, Any]]:
        """Retrieve exact match via hash or semantic match via vector distance scoring."""
        db = await self._get_conn()
        q_hash = self._hash_query(query)
        
        # 1. Exact hash check (O(1))
        cursor = await db.execute(
            "SELECT response_json, created_at FROM semantic_cache WHERE query_hash = ?",
            (q_hash,),
        )
        row = await cursor.fetchone()
        
        if row:
            resp_json, created_at = row
            if time.time() - created_at <= self.ttl:
                return json.loads(resp_json)

        # 2. Semantic vector distance check if embedding provided
        if embedding:
            emb_blob, norm = self._pack_vector(embedding)
            current_time = time.time()
            
            cursor = await db.execute(
                "SELECT query_hash, embedding, norm, response_json, created_at FROM semantic_cache WHERE ? - created_at <= ?",
                (current_time, self.ttl)
            )
            rows = await cursor.fetchall()
            
            best_score = -1.0
            best_response = None
            
            for _, db_emb_blob, db_norm, resp_json, _ in rows:
                if not db_emb_blob:
                    continue
                db_vector = self._unpack_vector(db_emb_blob)
                score = self._cosine_similarity(embedding, norm, db_vector, db_norm)
                if score > best_score:
                    best_score = score
                    best_response = resp_json
                    
            if best_score >= self.similarity_threshold and best_response:
                return json.loads(best_response)

        return None

    async def set(self, query: str, response: Dict[str, Any], embedding: Optional[List[float]] = None) -> None:
        db = await self._get_conn()
        q_hash = self._hash_query(query)
        
        emb_blob = None
        norm = 1.0
        if embedding:
            emb_blob, norm = self._pack_vector(embedding)

        await db.execute(
            """
            INSERT OR REPLACE INTO semantic_cache (query_hash, query_text, embedding, norm, response_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (q_hash, query.strip(), emb_blob, norm, json.dumps(response), time.time()),
        )
        await db.commit()

    async def clear(self) -> None:
        db = await self._get_conn()
        await db.execute("DELETE FROM semantic_cache")
        await db.commit()