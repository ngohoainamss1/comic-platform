"""Async graph-of-thoughts traversal with duplicate suppression."""
from __future__ import annotations

from collections.abc import Awaitable, Callable, Hashable, Sequence
from dataclasses import dataclass
from typing import Generic, TypeVar

T = TypeVar("T")
NeighborsFn = Callable[[T], Awaitable[Sequence[T]]]
ScoreFn = Callable[[T], Awaitable[float]]
KeyFn = Callable[[T], Hashable]

@dataclass(frozen=True, slots=True)
class GraphSearchResult(Generic[T]):
    best: T
    scores: dict[Hashable, float]
    visited: tuple[T, ...]

async def graph_of_thoughts(initial: T, neighbors: NeighborsFn[T], score: ScoreFn[T], *,
    iterations: int = 10, key: KeyFn[T] = lambda value: value) -> GraphSearchResult[T]:
    """Explore a bounded graph, evaluating every unique encountered thought."""
    if iterations < 0:
        raise ValueError("iterations must be non-negative")
    queue, known, visited, scores = [initial], {key(initial)}, [], {}
    while queue and len(visited) <= iterations:
        node = queue.pop(0)
        visited.append(node)
        scores[key(node)] = await score(node)
        if len(visited) > iterations:
            break
        for child in await neighbors(node):
            child_key = key(child)
            if child_key not in known:
                known.add(child_key)
                queue.append(child)
    best = max(visited, key=lambda node: scores[key(node)])
    return GraphSearchResult(best, scores, tuple(visited))
