"""
Context Window Compressor & Memory Summarizer (Inspired by MemGPT).
Automatically compresses long conversation histories into concise episodic summaries
when token limits approach, preventing context overflow.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


class ContextCompressor:
    """Compresses long conversation turns into hierarchical summaries."""

    def __init__(self, max_turns_before_compression: int = 4) -> None:
        self.max_turns = max_turns_before_compression

    def should_compress(self, turns: List[str]) -> bool:
        return len(turns) > self.max_turns

    def compress(self, turns: List[str]) -> List[str]:
        if not self.should_compress(turns):
            return turns

        older_turns = turns[:-2]
        recent_turns = turns[-2:]

        summary = f"[Episodic Summary of {len(older_turns)} older turns]: " + " ".join([t[:60] for t in older_turns])
        return [summary] + recent_turns
