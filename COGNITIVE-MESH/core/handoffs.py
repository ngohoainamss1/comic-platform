"""
OpenAI Swarm-Inspired Dynamic Agent Handoffs (`handoffs.py`).
Allows agents to dynamically transfer control and context to specialized expert agents on-the-fly.
"""

from __future__ import annotations

import re
from typing import Any, Dict, Optional


def create_handoff(target_agent_id: str, reason: str = "") -> str:
    """Create a standardized handoff command string returned by an agent."""
    return f"__HANDOFF_TO_{target_agent_id}__{f': {reason}' if reason else ''}"


def parse_handoff(response_content: str) -> Optional[str]:
    """Parse a response to check if an agent requested a handoff to another specialist."""
    match = re.search(r"__HANDOFF_TO_([a-zA-Z0-9_-]+)__", response_content)
    if match:
        return match.group(1)
    return None
