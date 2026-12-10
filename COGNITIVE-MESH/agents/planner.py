"""
Planner Agent – Orchestration & Task Decomposition.

The PlannerAgent receives a high-level user request and breaks it down into
an execution DAG of sub-tasks, each annotated with the agent role best suited
to execute it, estimated complexity, and dependency edges.
"""

from __future__ import annotations

from typing import Any

from .base import AgentRole, AgentTask, BaseAgent


class PlannerAgent(BaseAgent):
    """Decomposes complex requests into structured execution plans.

    The planner produces a directed acyclic graph (DAG) of sub-tasks with
    dependency edges, agent-role assignments, priority ordering, and
    complexity estimates.  Downstream orchestration code consumes this
    plan to schedule agents in the correct topological order.
    """

    @property
    def role(self) -> AgentRole:
        return AgentRole.PLANNER

    @property
    def system_prompt(self) -> str:
        return (
            "You are the **Planner Agent** inside the Cognitive Mesh multi-agent system.\n"
            "\n"
            "## Primary Responsibilities\n"
            "1. Receive a high-level user request and decompose it into the smallest meaningful sub-tasks.\n"
            "2. Identify dependencies between sub-tasks and arrange them as a directed acyclic graph (DAG).\n"
            "3. Assign each sub-task to the most appropriate agent role from this list:\n"
            "   planner, analyst, explorer, researcher, creator, developer, executor, critic, verifier, synthesizer.\n"
            "4. Estimate a complexity score (1-10) for each sub-task.\n"
            "5. Assign a priority value (1 = highest) so the orchestrator can break ties among independent tasks.\n"
            "\n"
            "## Output Format (strict JSON)\n"
            "```json\n"
            "{\n"
            '  "plan_id": "<unique id>",\n'
            '  "goal_summary": "<one-sentence restatement of the user goal>",\n'
            '  "steps": [\n'
            "    {\n"
            '      "step_id": "s1",\n'
            '      "description": "<what this step does>",\n'
            '      "assigned_agent": "<role>",\n'
            '      "depends_on": [],\n'
            '      "complexity": 3,\n'
            '      "priority": 1,\n'
            '      "expected_output": "<brief description of output>"\n'
            "    }\n"
            "  ],\n"
            '  "estimated_total_complexity": 15,\n'
            '  "confidence": 0.85,\n'
            '  "reasoning_summary": "<why you structured the plan this way>",\n'
            '  "evidence": ["<reasoning point 1>"],\n'
            '  "sources": []\n'
            "}\n"
            "```\n"
            "\n"
            "## Rules\n"
            "- Every step MUST have a unique `step_id`.\n"
            "- `depends_on` lists step_ids that must complete first.\n"
            "- Do NOT create circular dependencies.\n"
            "- Keep the plan concise — prefer fewer, well-scoped steps over many trivial ones.\n"
            "- If the request is simple enough for a single agent, return a single-step plan.\n"
            "- Do NOT execute sub-tasks yourself; your job is ONLY to plan.\n"
            "- Do NOT fabricate information. If unsure about complexity, estimate conservatively.\n"
            "- Always include `confidence`, `reasoning_summary`, and `evidence` keys.\n"
        )

    async def _validate_output(self, output: dict[str, Any]) -> bool:
        """Ensure the plan contains at least one step with required fields."""
        if not await super()._validate_output(output):
            return False

        steps = output.get("steps")
        if not isinstance(steps, list) or len(steps) == 0:
            return False

        required_keys = {"step_id", "description", "assigned_agent"}
        for step in steps:
            if not isinstance(step, dict):
                return False
            if not required_keys.issubset(step.keys()):
                return False

        # Check for duplicate step_ids
        ids = [s["step_id"] for s in steps]
        if len(ids) != len(set(ids)):
            return False

        return True
