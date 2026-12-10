"""Verification, fact-checking (CoVe), and evaluation subsystems."""
from __future__ import annotations

from verification.fact_checker import ChainOfVerification
from verification.evaluator import QualityEvaluator

__all__ = ["ChainOfVerification", "QualityEvaluator"]
