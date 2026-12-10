"""Language Agent Tree Search (LATS) using injectable policy and evaluator callbacks."""
from __future__ import annotations

import math
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from typing import Generic, TypeVar

T = TypeVar("T")
ExpandFn = Callable[[T], Awaitable[Sequence[T]]]
RewardFn = Callable[[T], Awaitable[float]]

@dataclass(frozen=True, slots=True)
class LATSResult(Generic[T]):
    best: T
    rewards: dict[int, float]
    visits: dict[int, int]

async def lats(initial: T, expand: ExpandFn[T], reward: RewardFn[T], *, simulations: int = 10,
    exploration: float = 1.414) -> LATSResult[T]:
    """Run a compact UCB-guided tree search; states are identified by object identity."""
    if simulations < 1 or exploration < 0:
        raise ValueError("simulations must be positive and exploration non-negative")
    nodes, parent, children = [initial], {id(initial): None}, {}
    rewards, visits = {}, {}
    for _ in range(simulations):
        node = initial
        while children.get(id(node)):
            total = max(1, visits.get(id(node), 0))
            node = max(children[id(node)], key=lambda child: rewards.get(id(child), 0) / max(1, visits.get(id(child), 0)) + exploration * math.sqrt(math.log(total + 1) / max(1, visits.get(id(child), 0))))
        generated = list(await expand(node))
        if generated:
            children[id(node)] = generated
            for child in generated:
                nodes.append(child); parent[id(child)] = node
            node = generated[0]
        value = await reward(node)
        while node is not None:
            ident = id(node); visits[ident] = visits.get(ident, 0) + 1; rewards[ident] = rewards.get(ident, 0) + value
            node = parent[ident]
    best = max(nodes, key=lambda node: rewards.get(id(node), float("-inf")) / max(1, visits.get(id(node), 0)))
    return LATSResult(best, rewards, visits)
