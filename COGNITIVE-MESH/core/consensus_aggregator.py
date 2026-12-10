"""
Multi-Agent Ensemble Consensus & Voting Aggregator (Inspired by Mixture of Agents - MoA).
Aggregates parallel agent predictions, performs confidence calibration, and selects optimal consensus.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class AgentPrediction:
    agent_id: str
    output: str
    confidence: float = 0.5


class ConsensusAggregator:
    """Aggregates multi-agent predictions using weighted voting and confidence calibration."""

    def __init__(self, confidence_weight: float = 0.7) -> None:
        self.confidence_weight = confidence_weight

    def aggregate(self, predictions: List[AgentPrediction]) -> tuple[str, float]:
        if not predictions:
            return "", 0.0

        scores: Dict[str, float] = {}
        for p in predictions:
            text = p.output.strip()
            score = p.confidence * self.confidence_weight + (1.0 - self.confidence_weight)
            scores[text] = scores.get(text, 0.0) + score

        best_output = max(scores, key=scores.get)
        calibrated_confidence = min(1.0, scores[best_output] / len(predictions))
        return best_output, round(calibrated_confidence, 3)
