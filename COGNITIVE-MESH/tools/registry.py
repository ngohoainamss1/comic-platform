"""Tool registry and decorator for agent-executable tools."""
from __future__ import annotations

import functools
import inspect
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass
class ToolDefinition:
    name: str
    description: str
    func: Callable[..., Any]
    parameters: Dict[str, Any] = field(default_factory=dict)


class ToolRegistry:
    """Registry for registering and executing agent tools."""

    def __init__(self) -> None:
        self._tools: Dict[str, ToolDefinition] = {}

    def register(self, name: Optional[str] = None, description: Optional[str] = None) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
            tool_name = name or func.__name__
            tool_desc = description or func.__doc__ or "No description provided."
            
            sig = inspect.signature(func)
            params = {
                param.name: str(param.annotation) if param.annotation != inspect.Parameter.empty else "Any"
                for param in sig.parameters.values()
            }

            self._tools[tool_name] = ToolDefinition(
                name=tool_name,
                description=tool_desc.strip(),
                func=func,
                parameters=params,
            )

            @functools.wraps(func)
            async def wrapper(*args: Any, **kwargs: Any) -> Any:
                if inspect.iscoroutinefunction(func):
                    return await func(*args, **kwargs)
                return func(*args, **kwargs)

            return wrapper
        return decorator

    def get_tool(self, name: str) -> Optional[ToolDefinition]:
        return self._tools.get(name)

    def list_tools(self) -> List[ToolDefinition]:
        return list(self._tools.values())

    async def execute(self, name: str, **kwargs: Any) -> Any:
        tool_def = self.get_tool(name)
        if not tool_def:
            raise ValueError(f"Tool '{name}' not found in registry.")
        if inspect.iscoroutinefunction(tool_def.func):
            return await tool_def.func(**kwargs)
        return tool_def.func(**kwargs)


# Global registry instance
default_registry = ToolRegistry()
tool = default_registry.register
