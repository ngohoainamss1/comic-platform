"""
Unit tests for Diff Patcher and Caching Headers.
"""

from __future__ import annotations

import pytest
from pathlib import Path
from core.diff_patcher import DiffPatcher
from providers.caching_headers import get_caching_headers


def test_diff_patcher(tmp_path: Any) -> None:
    f = tmp_path / "sample.py"
    f.write_text("def hello():\n    return 'old'\n", encoding="utf-8")

    diff = """
<<<< SEARCH
    return 'old'
====
    return 'new'
>>>> REPLACE
"""
    success = DiffPatcher.apply_diff_patch(f, diff)
    assert success
    assert "return 'new'" in f.read_text(encoding="utf-8")


def test_caching_headers() -> None:
    headers = get_caching_headers("test_key")
    assert headers["Authorization"] == "Bearer test_key"
    assert "X-Enable-Prompt-Caching" in headers
