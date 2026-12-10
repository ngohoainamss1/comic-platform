"""
Diff-Based Autonomous Patching Engine (`diff_patcher.py`).
Applies surgical search-and-replace code blocks for high-precision, token-efficient code evolution.
"""

from __future__ import annotations
import ast

import re
from pathlib import Path
from typing import Optional
import structlog

logger = structlog.get_logger(__name__)


class DiffPatcher:
    """Applies surgical SEARCH/REPLACE diff blocks to source files."""

    @staticmethod
    def apply_diff_patch(file_path: str | Path, diff_content: str) -> bool:
        p = Path(file_path)
        if not p.exists():
            return False

        original = p.read_text(encoding="utf-8")
        
        # Parse SEARCH / REPLACE blocks
        pattern = r"<<<<\s*SEARCH\s*\n(.*?)\n====(=*)\n(.*?)\n>>>>\s*REPLACE"
        matches = list(re.finditer(pattern, diff_content, re.DOTALL))

        if not matches:
            # Fallback: if entire content provided as python code block
            if "```python" in diff_content:
                code = diff_content.split("```python")[1].split("```")[0].strip()
            elif "```" in diff_content:
                code = diff_content.split("```")[1].split("```")[0].strip()
            else:
                code = diff_content.strip()
            
            if len(code) > 20:
                p.write_text(code, encoding="utf-8")
                return True
            return False

        updated = original
        for match in matches:
            search_block = match.group(1)
            replace_block = match.group(3)
            if search_block in updated:
                updated = updated.replace(search_block, replace_block, 1)
            else:
                return False

        try:
            ast.parse(updated)
        except SyntaxError as e:
            logger.warning("diff_patcher.syntax_error_rejected", error=str(e))
            return False
        p.write_text(updated, encoding="utf-8")
        return True
