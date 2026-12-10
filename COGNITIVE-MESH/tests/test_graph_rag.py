"""
Unit tests for GraphRAG Knowledge Graph Engine.
"""

from __future__ import annotations

import pytest
from knowledge.graph_rag import GraphRAG


def test_graph_rag_traversal() -> None:
    g = GraphRAG()
    g.add_entity("Cognitive Mesh", "Framework", "Multi-agent orchestration system")
    g.add_entity("MetaBrain", "Component", "Complexity router and task planner")
    g.add_entity("Orchestrator", "Component", "End-to-end execution pipeline")

    g.add_relationship("Cognitive Mesh", "MetaBrain", "contains")
    g.add_relationship("Cognitive Mesh", "Orchestrator", "contains")
    g.add_relationship("MetaBrain", "Orchestrator", "feeds_plan_to")

    hops = g.multi_hop_query("Cognitive Mesh", max_hops=2)
    assert len(hops) >= 3
    assert any("MetaBrain" in h for h in hops)
    assert any("Orchestrator" in h for h in hops)
