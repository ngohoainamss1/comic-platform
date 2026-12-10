"""Round-based async debate with an injectable speaker and judge."""
from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from typing import TypeVar

T = TypeVar("T")
Speaker = Callable[[str, tuple[T, ...]], Awaitable[T]]
Judge = Callable[[str, tuple[T, ...]], Awaitable[T]]

@dataclass(frozen=True, slots=True)
class DebateResult:
    transcript: tuple[object, ...]
    verdict: object

async def debate(question: str, speakers: Sequence[Speaker[T]], judge: Judge[T], *, rounds: int = 2) -> DebateResult:
    """Collect each speaker's response per round, then ask the judge for a verdict."""
    if not speakers or rounds < 1:
        raise ValueError("at least one speaker and one round are required")
    transcript: list[T] = []
    for _ in range(rounds):
        prior = tuple(transcript)
        transcript.extend(await asyncio.gather(*(speaker(question, prior) for speaker in speakers)))
    verdict = await judge(question, tuple(transcript))
    return DebateResult(tuple(transcript), verdict)
