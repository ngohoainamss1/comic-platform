"""Mixture-of-Agents orchestration with parallel workers and an aggregator."""
from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from typing import TypeVar

T = TypeVar("T")
Worker = Callable[[str], Awaitable[T]]
Aggregator = Callable[[str, tuple[T, ...]], Awaitable[T]]

@dataclass(frozen=True, slots=True)
class MixtureResult:
    proposals: tuple[object, ...]
    answer: object

async def mixture_of_agents(prompt: str, workers: Sequence[Worker[T]], aggregate: Aggregator[T]) -> MixtureResult:
    """Run independent specialists concurrently and aggregate all their proposals."""
    if not workers:
        raise ValueError("at least one worker is required")
    proposals = tuple(await asyncio.gather(*(worker(prompt) for worker in workers)))
    return MixtureResult(proposals, await aggregate(prompt, proposals))
