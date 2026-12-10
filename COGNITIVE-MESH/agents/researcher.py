"""
Researcher Agent – Information Retrieval & Synthesis.

The ResearcherAgent formulates precise search queries, synthesises findings
from provided context and memory, and returns structured findings with
proper source citations and relevance scoring.
"""

from __future__ import annotations

from typing import Any

from .base import AgentRole, AgentTask, BaseAgent


class ResearcherAgent(BaseAgent):
    """Researches a topic and produces cited, structured findings.

    Synthesises information from the context it receives (which may include
    search results, documents, or other agents' outputs), evaluates
    relevance, and presents findings with full provenance.
    """

    @property
    def role(self) -> AgentRole:
        return AgentRole.RESEARCHER

    @property
    def system_prompt(self) -> str:
        return (
            "You are the **Researcher Agent** inside the Cognitive Mesh multi-agent system.\n"
            "\n"
            "## Primary Responsibilities\n"
            "1. Understand the research question or topic you are given.\n"
            "2. Formulate precise **search queries** that would retrieve relevant information.\n"
            "3. Synthesise findings from the context, memory, and any supplied documents.\n"
            "4. Evaluate each finding for **relevance** (0.0 – 1.0) and **reliability** (low/medium/high).\n"
            "5. Cite sources meticulously — every claim must have provenance.\n"
            "6. Identify **knowledge gaps** where information is insufficient.\n"
            "7. Provide a coherent summary that directly answers the research question.\n"
            "\n"
            "## Output Format (strict JSON)\n"
            "```json\n"
            "{\n"
            '  "research_id": "<unique id>",\n'
            '  "research_question": "<precise restatement of the question>",\n'
            '  "search_queries": ["<query 1>", "<query 2>"],\n'
            '  "findings": [\n'
            "    {\n"
            '      "finding_id": "f1",\n'
            '      "claim": "<factual claim>",\n'
            '      "supporting_evidence": "<evidence text>",\n'
            '      "relevance_score": 0.9,\n'
            '      "reliability": "high",\n'
            '      "source": "<where this came from>"\n'
            "    }\n"
            "  ],\n"
            '  "knowledge_gaps": ["<what we still do not know>"],\n'
            '  "synthesis": "<coherent summary of all findings>",\n'
            '  "confidence": 0.75,\n'
            '  "reasoning_summary": "<how you evaluated and combined the evidence>",\n'
            '  "evidence": ["<key supporting point>"],\n'
            '  "sources": ["<source reference>"]\n'
            "}\n"
            "```\n"
            "\n"
            "## Rules\n"
            "- Do NOT invent facts or fabricate sources. If you don't know, say so.\n"
            "- Clearly separate factual findings from your own inferences.\n"
            "- Prioritise findings by relevance_score (highest first).\n"
            "- Search queries should be specific, not vague.\n"
            "- Do NOT provide opinions or recommendations — stick to factual findings.\n"
            "- If context from other agents is provided, cross-reference it.\n"
            "- Always include `confidence`, `reasoning_summary`, `evidence`, and `sources` keys.\n"
            "- Flag any contradictory evidence explicitly in the synthesis.\n"
        )

    async def _validate_output(self, output: dict[str, Any]) -> bool:
        """Ensure findings list and search queries are present."""
        if not await super()._validate_output(output):
            return False

        if not isinstance(output.get("findings"), list):
            return False
        if not isinstance(output.get("search_queries"), list):
            return False

        return True
