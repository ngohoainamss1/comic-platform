"""
Cognitive Mesh — Working Memory
================================

In-memory store for the *current* task's context.  Items are ranked by
relevance and recency so the context window presented to agents stays
within a configurable limit.

Usage::

    from memory.working_memory import WorkingMemory

    wm = WorkingMemory(max_items=50)
    wm.add("user_query", "How does photosynthesis work?", relevance=1.0)
    wm.add("search_result", "Plants convert CO₂ …", relevance=0.8)
    context = wm.get_context(top_n=10)
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------


@dataclass(order=False)
class ContextItem:
    """A single piece of context stored in working memory.

    Attributes:
        item_id: Unique identifier.
        category: Semantic label (e.g. ``"user_query"``, ``"tool_result"``).
        content: The actual data (string, dict, etc.).
        relevance: Manually assigned relevance score in [0, 1].
        created_at: Monotonic timestamp for recency ordering.
        metadata: Arbitrary extra info (source URL, agent_id, …).
    """

    category: str
    content: Any
    relevance: float = 0.5
    item_id: str = field(default_factory=lambda: uuid4().hex[:12])
    created_at: float = field(default_factory=time.monotonic)
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def score(self) -> float:
        """Combined score used for context windowing.

        Higher is better.  Currently a simple weighted sum of *relevance*
        (70 %) and *recency* (30 %).  Recency is normalised so that the
        most-recent item has recency = 1.0; older items decay linearly
        toward 0.0 over 600 seconds (10 min).
        """
        age = time.monotonic() - self.created_at
        recency = max(0.0, 1.0 - age / 600.0)
        return 0.7 * self.relevance + 0.3 * recency


# ---------------------------------------------------------------------------
# Working Memory
# ---------------------------------------------------------------------------


class WorkingMemory:
    """In-memory context store scoped to one task.

    Parameters:
        max_items: Hard cap on items kept in memory.  When exceeded the
            lowest-scoring items are evicted.
    """

    def __init__(self, max_items: int = 100) -> None:
        self._items: dict[str, ContextItem] = {}
        self.max_items = max_items

    # -- Mutators -------------------------------------------------------------

    def add(
        self,
        category: str,
        content: Any,
        *,
        relevance: float = 0.5,
        metadata: dict[str, Any] | None = None,
    ) -> ContextItem:
        """Add a new context item.

        Args:
            category: Semantic label.
            content: Payload data.
            relevance: Relevance score (0–1).
            metadata: Optional extra metadata.

        Returns:
            The created :class:`ContextItem`.
        """
        item = ContextItem(
            category=category,
            content=content,
            relevance=max(0.0, min(1.0, relevance)),
            metadata=metadata or {},
        )
        self._items[item.item_id] = item
        self._enforce_limit()
        return item

    def update_relevance(self, item_id: str, relevance: float) -> None:
        """Update the relevance score of an existing item.

        Args:
            item_id: ID of the item to update.
            relevance: New relevance score (clamped to [0, 1]).

        Raises:
            KeyError: If *item_id* is not found.
        """
        if item_id not in self._items:
            raise KeyError(f"Context item {item_id!r} not found")
        self._items[item_id].relevance = max(0.0, min(1.0, relevance))

    def remove(self, item_id: str) -> None:
        """Remove a specific item by ID.

        Args:
            item_id: ID of the item to remove.
        """
        self._items.pop(item_id, None)

    def clear(self) -> None:
        """Remove **all** items (e.g. on task completion)."""
        self._items.clear()

    # -- Accessors ------------------------------------------------------------

    def get_context(
        self,
        top_n: int | None = None,
        category: str | None = None,
    ) -> list[ContextItem]:
        """Return the most relevant context items.

        Args:
            top_n: Maximum number of items to return.  ``None`` returns all.
            category: If given, filter to items matching this category.

        Returns:
            List of :class:`ContextItem` sorted by descending score.
        """
        items = list(self._items.values())
        if category:
            items = [i for i in items if i.category == category]
        items.sort(key=lambda i: i.score, reverse=True)
        if top_n is not None:
            items = items[:top_n]
        return items

    def get_by_id(self, item_id: str) -> ContextItem | None:
        """Retrieve a single item by its ID.

        Args:
            item_id: Item identifier.

        Returns:
            The item, or ``None`` if not found.
        """
        return self._items.get(item_id)

    @property
    def size(self) -> int:
        """Number of items currently stored."""
        return len(self._items)

    @property
    def categories(self) -> set[str]:
        """Set of distinct categories present in memory."""
        return {item.category for item in self._items.values()}

    # -- Context window helpers -----------------------------------------------

    def to_prompt_lines(self, top_n: int = 20) -> list[str]:
        """Format the top-N items as plain-text lines suitable for LLM prompts.

        Args:
            top_n: Number of items to include.

        Returns:
            List of formatted strings, one per item.
        """
        lines: list[str] = []
        for item in self.get_context(top_n=top_n):
            content_str = (
                str(item.content)[:500]
                if not isinstance(item.content, str)
                else item.content[:500]
            )
            lines.append(
                f"[{item.category}] (relevance={item.relevance:.2f}) {content_str}"
            )
        return lines

    # -- Internal -------------------------------------------------------------

    def _enforce_limit(self) -> None:
        """Evict lowest-score items when capacity is exceeded."""
        if len(self._items) <= self.max_items:
            return
        ranked = sorted(self._items.values(), key=lambda i: i.score)
        excess = len(self._items) - self.max_items
        for item in ranked[:excess]:
            del self._items[item.item_id]

    # -- Dunder ---------------------------------------------------------------

    def __len__(self) -> int:
        return self.size

    def __repr__(self) -> str:
        return (
            f"WorkingMemory(items={self.size}, max_items={self.max_items}, "
            f"categories={self.categories})"
        )
