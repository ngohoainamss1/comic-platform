"""Iterative self-refinement driven by an async critique callback."""
from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import TypeVar

T = TypeVar("T")
Critic = Callable[[T], Awaitable[str]]
Refiner = Callable[[T, str], Awaitable[T]]
Accept = Callable[[T, str], Awaitable[bool]]

@dataclass(frozen=True, slots=True)
class ReflectionResult:
    answer: object
    critiques: tuple[str, ...]
    iterations: int

async def reflect_and_refine(initial: T, critique: Critic[T], refine: Refiner[T], *, iterations: int = 3,
    accept: Accept[T] | None = None) -> ReflectionResult:
    """Critique and improve an answer, stopping early when ``accept`` approves it."""
    if iterations < 0:
        raise ValueError("iterations must be non-negative")
    answer, critiques = initial, []
    for _ in range(iterations):
        feedback = await critique(answer)
        critiques.append(feedback)
        if accept is not None and await accept(answer, feedback): break
        answer = await refine(answer, feedback)
    return ReflectionResult(answer, tuple(critiques), len(critiques))
