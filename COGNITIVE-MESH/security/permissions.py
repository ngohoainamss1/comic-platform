"""Permission enforcement and allowlist management for tool execution and actions."""
from __future__ import annotations

from enum import Enum
from typing import Set


class PermissionLevel(Enum):
    READ_ONLY = "read_only"
    SAFE_MUTATE = "safe_mutate"
    UNRESTRICTED = "unrestricted"


class PermissionManager:
    """Manages allowed operations and tool permissions."""

    def __init__(self, level: PermissionLevel = PermissionLevel.SAFE_MUTATE) -> None:
        self.level = level
        self._blocked_tools: Set[str] = set()

    def block_tool(self, tool_name: str) -> None:
        self._blocked_tools.add(tool_name)

    def is_allowed(self, tool_name: str) -> bool:
        if tool_name in self._blocked_tools:
            return False
        if self.level == PermissionLevel.READ_ONLY and "write" in tool_name.lower():
            return False
        return True
