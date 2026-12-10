"""Unit tests for the provider-agnostic reasoning primitives."""
import pytest

from reasoning import (
    backtrack, debate, graph_of_thoughts, lats, mixture_of_agents,
    reflect_and_refine, self_consistency, tree_of_thoughts,
)

@pytest.mark.asyncio
async def test_self_consistency_and_moa() -> None:
    values = iter(["yes", "no", "yes"])
    result = await self_consistency("q", lambda _: _next(values), samples=3)
    assert result.answer == "yes" and result.votes["yes"] == 2
    mixed = await mixture_of_agents("q", [_constant("a"), _constant("b")], lambda _, xs: _value("/".join(xs)))
    assert mixed.answer == "a/b"

@pytest.mark.asyncio
async def test_search_primitives() -> None:
    async def expand(n: int): return [n + 1, n + 2] if n < 3 else []
    async def score(n: int): return float(n)
    tree = await tree_of_thoughts(0, expand, score, depth=2, beam_width=2)
    graph = await graph_of_thoughts(0, expand, score, iterations=4)
    search = await lats(0, expand, score, simulations=4)
    assert tree.best.state >= 3 and graph.best >= 3 and search.best >= 0

@pytest.mark.asyncio
async def test_backtracking_debate_and_reflection() -> None:
    async def choices(path): return [1, 2] if not path else []
    async def valid(path): return not path or path[0] == 2
    async def goal(path): return len(path) == 1
    assert await backtrack(choices, valid, goal) == (2,)
    outcome = await debate("q", [_constant("pro"), _constant("con")], lambda _, turns: _value(turns[0]), rounds=2)
    assert len(outcome.transcript) == 4 and outcome.verdict == "pro"
    reflected = await reflect_and_refine("draft", _constant("fix"), lambda answer, note: _value(answer + "!"), iterations=2)
    assert reflected.answer == "draft!!"

async def _value(value): return value

async def _next(values): return next(values)

def _constant(value):
    async def callback(*_): return value
    return callback
