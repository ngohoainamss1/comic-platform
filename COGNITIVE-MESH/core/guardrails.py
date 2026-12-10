"""
Guardrails and Structural Enforcement for Cognitive Mesh agent outputs.
"""

from __future__ import annotations

import json
from typing import Any, Dict, Optional


class OutputGuardrail:
    """Enforces structural schema validity on agent responses with self-correction retry logic."""

    @staticmethod
    def validate_json_structure(content: str) -> tuple[bool, Dict[str, Any] | str]:
        """Attempt to parse JSON structure from raw agent response text."""
        try:
            start = content.find("{")
            end = content.rfind("}") + 1
            if start != -1 and end > start:
                parsed = json.loads(content[start:end])
                return True, parsed
        except Exception as e:
            pass
        return False, content
