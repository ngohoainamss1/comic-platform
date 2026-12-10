"""Async self-consistency sampling and deterministic vote selection."""
from __future__ import annotations

import asyncio
from collections import Counter
from collections.abc import Awaitable, Callable, Hashable, Sequence
from dataclasses import dataclass
from typing import Generic, TypeVar

T = TypeVar("T")
PromptFn = Callable[[str], Awaitable[T]]
KeyFn = Callable[[T], Hashable]


@dataclass(frozen=True, slots=True)
class ConsistencyResult(Generic[T]):
    answer: T
    samples: tuple[T, ...]
    votes: dict[Hashable, int]


async def self_consistency(
    prompt: str, sample: PromptFn[T], *, samples: int = 3, key: KeyFn[T] = lambda value: value
) -> ConsistencyResult[T]:
    """Sample independently and return the first answer in the largest vote group."""
    if samples < 1:
        raise ValueError("samples must be at least 1")
    answers = tuple(await asyncio.gather(*(sample(prompt) for _ in range(samples))))
    counts = Counter(key(answer) for answer in answers)
    winner = max(counts, key=counts.get)
    return ConsistencyResult(next(answer for answer in answers if key(answer) == winner), answers, dict(counts))
