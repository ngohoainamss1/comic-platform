"""
Cognitive Mesh Observability Package
=====================================

Structured logging and metrics collection for system observability.

Exports:
    - setup_logging: Configure structured logging
    - get_logger: Get a bound structlog logger
    - MetricsCollector: Singleton metrics tracker
"""

from observability.logging import setup_logging, get_logger
from observability.metrics import MetricsCollector

__all__ = [
    "setup_logging",
    "get_logger",
    "MetricsCollector",
]
