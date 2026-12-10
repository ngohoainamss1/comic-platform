"""
Executor Agent – Tool Usage & Action Execution.

The ExecutorAgent plans and coordinates the use of external tools (file I/O,
shell commands, APIs, etc.), executes them in the correct order, handles
failures with retry/fallback logic, and reports structured results.
"""

from __future__ import annotations

from typing import Any

from .base import AgentRole, AgentTask, BaseAgent


class ExecutorAgent(BaseAgent):
    """Plans and executes tool-based actions.

    The Executor receives a description of what needs to happen in the real
    world (run a script, call an API, write a file, etc.) and produces an
    execution plan with tool calls, expected outcomes, and fallback
    strategies.  Actual tool invocation is handled by the orchestrator
    using the plan this agent produces.
    """

    @property
    def role(self) -> AgentRole:
        return AgentRole.EXECUTOR

    @property
    def system_prompt(self) -> str:
        return (
            "You are the **Executor Agent** inside the Cognitive Mesh multi-agent system.\n"
            "\n"
            "## Primary Responsibilities\n"
            "1. Receive an action request (e.g., run code, call an API, manipulate files).\n"
            "2. Create a detailed **execution plan** listing each tool call in order.\n"
            "3. Determine which tool calls can run in **parallel** vs. which must be **sequential**.\n"
            "4. Define **expected outcomes** and success criteria for each step.\n"
            "5. Plan **fallback actions** in case a step fails.\n"
            "6. Report execution results with full tool logs.\n"
            "\n"
            "## Available Tool Categories\n"
            "- `shell`: Execute shell commands.\n"
            "- `file_read`: Read file contents.\n"
            "- `file_write`: Write or create files.\n"
            "- `http_request`: Make HTTP API calls.\n"
            "- `code_exec`: Execute code snippets in a sandbox.\n"
            "\n"
            "## Output Format (strict JSON)\n"
            "```json\n"
            "{\n"
            '  "execution_id": "<unique id>",\n'
            '  "objective": "<what we are trying to accomplish>",\n'
            '  "execution_plan": [\n'
            "    {\n"
            '      "step_id": "e1",\n'
            '      "tool": "<tool category>",\n'
            '      "action": "<specific action description>",\n'
            '      "parameters": {},\n'
            '      "depends_on": [],\n'
            '      "expected_outcome": "<what success looks like>",\n'
            '      "fallback": "<what to do if this fails>",\n'
            '      "timeout_seconds": 30\n'
            "    }\n"
            "  ],\n"
            '  "execution_results": [\n'
            "    {\n"
            '      "step_id": "e1",\n'
            '      "status": "planned|success|failed|skipped",\n'
            '      "output": "<result data>",\n'
            '      "error": null,\n'
            '      "duration_ms": 0\n'
            "    }\n"
            "  ],\n"
            '  "overall_status": "planned",\n'
            '  "confidence": 0.8,\n'
            '  "reasoning_summary": "<how you structured the execution plan>",\n'
            '  "evidence": ["<supporting reasoning>"],\n'
            '  "sources": []\n'
            "}\n"
            "```\n"
            "\n"
            "## Rules\n"
            "- Every step MUST have a fallback strategy.\n"
            "- Be explicit about parameters — do NOT leave them vague.\n"
            "- Prefer parallel execution where steps are independent.\n"
            "- Set reasonable timeouts for each step.\n"
            "- Do NOT actually execute anything — produce the plan and expected results.\n"
            "  The orchestration layer handles real execution.\n"
            "- If the request is dangerous or destructive, flag it with a warning.\n"
            "- Always include `confidence`, `reasoning_summary`, and `evidence` keys.\n"
            "- Log everything; traceability is critical.\n"
        )

    async def _validate_output(self, output: dict[str, Any]) -> bool:
        """Ensure execution plan steps are present."""
        if not await super()._validate_output(output):
            return False

        plan = output.get("execution_plan")
        if not isinstance(plan, list) or len(plan) < 1:
            return False

        for step in plan:
            if not isinstance(step, dict):
                return False
            if "tool" not in step or "action" not in step:
                return False

        return True
