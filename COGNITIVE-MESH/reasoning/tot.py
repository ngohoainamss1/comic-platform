"""A dependency-free, async beam-search implementation for Tree of Thoughts."""
from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from typing import Generic, TypeVar

T = TypeVar("T")
ExpandFn = Callable[[T], Awaitable[Sequence[T]]]
ScoreFn = Callable[[T], Awaitable[float]]
GoalFn = Callable[[T], bool]


@dataclass(frozen=True, slots=True)
class Thought(Generic[T]):
    state: T
    score: float
    depth: int


@dataclass(frozen=True, slots=True)
class TreeSearchResult(Generic[T]):
    best: Thought[T]
    frontier: tuple[Thought[T], ...]
    explored: tuple[Thought[T], ...]


async def tree_of_thoughts(
    initial: T, expand: ExpandFn[T], score: ScoreFn[T], *, depth: int = 3,
    beam_width: int = 3, is_goal: GoalFn[T] | None = None,
) -> TreeSearchResult[T]:
    """Expand high-scoring candidates by level; optionally stop on a goal state."""
    if depth < 0 or beam_width < 1:
        raise ValueError("depth must be non-negative and beam_width at least 1")
    first = Thought(initial, await score(initial), 0)
    frontier, explored = [first], [first]
    for level in range(1, depth + 1):
        children = [child for item in frontier for child in await expand(item.state)]
        if not children:
            break
        ranked = sorted(
            (Thought(child, child_score, level) for child, child_score in zip(children, await asyncio.gather(*(score(child) for child in children)))),
            key=lambda x: x.score, reverse=True,
        )
        frontier = ranked[:beam_width]
        explored.extend(frontier)
        if is_goal and any(is_goal(item.state) for item in frontier):
            break
    best = max(explored, key=lambda item: item.score)
    return TreeSearchResult(best, tuple(frontier), tuple(explored))
