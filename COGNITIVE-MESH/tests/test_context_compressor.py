"""
Unit tests for Context Window Compressor.
"""

from __future__ import annotations

import pytest
from memory.context_compressor import ContextCompressor


def test_context_compression() -> None:
    compressor = ContextCompressor(max_turns_before_compression=3)
    turns = [
        "User: Hello",
        "Assistant: Hi there",
        "User: How are you?",
        "Assistant: I am doing well",
    ]

    assert compressor.should_compress(turns)
    compressed = compressor.compress(turns)
    assert len(compressed) == 3
    assert "Episodic Summary" in compressed[0]
    assert compressed[1] == "User: How are you?"
    assert compressed[2] == "Assistant: I am doing well"
