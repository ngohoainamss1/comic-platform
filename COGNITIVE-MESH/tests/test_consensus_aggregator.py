"""
Unit tests for Multi-Agent Ensemble Consensus Aggregator.
"""

from __future__ import annotations

import pytest
from core.consensus_aggregator import ConsensusAggregator, AgentPrediction


def test_consensus_aggregation() -> None:
    aggregator = ConsensusAggregator(confidence_weight=0.5)
    preds = [
        AgentPrediction("agent_1", "Result A", confidence=0.9),
        AgentPrediction("agent_2", "Result A", confidence=0.8),
        AgentPrediction("agent_3", "Result B", confidence=0.6),
    ]

    best_out, conf = aggregator.aggregate(preds)
    assert best_out == "Result A"
    assert conf > 0.5
