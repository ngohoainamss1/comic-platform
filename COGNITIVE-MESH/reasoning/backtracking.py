"""Generic async backtracking for a sequence of candidate decisions."""
from __future__ import annotations

from collections.abc import Awaitable, Callable, Sequence
from typing import TypeVar

T = TypeVar("T")
ChoicesFn = Callable[[tuple[T, ...]], Awaitable[Sequence[T]]]
ValidFn = Callable[[tuple[T, ...]], Awaitable[bool]]
GoalFn = Callable[[tuple[T, ...]], Awaitable[bool]]

async def backtrack(choices: ChoicesFn[T], valid: ValidFn[T], goal: GoalFn[T], *, max_depth: int = 20) -> tuple[T, ...] | None:
    """Return the first valid goal path, or ``None`` after exhaustive bounded search."""
    if max_depth < 0:
        raise ValueError("max_depth must be non-negative")
    async def visit(path: tuple[T, ...]) -> tuple[T, ...] | None:
        if not await valid(path): return None
        if await goal(path): return path
        if len(path) == max_depth: return None
        for choice in await choices(path):
            found = await visit(path + (choice,))
            if found is not None: return found
        return None
    return await visit(())
