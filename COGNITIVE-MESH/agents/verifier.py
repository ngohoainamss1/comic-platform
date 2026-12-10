"""
Verifier Agent – Independent Claim Verification & Consistency Checks.

The VerifierAgent independently verifies claims, cross-checks information
against known sources, and runs logical consistency checks across the
outputs of multiple agents.
"""

from __future__ import annotations

from typing import Any

from .base import AgentRole, AgentTask, BaseAgent


class VerifierAgent(BaseAgent):
    """Independently verifies claims and checks consistency.

    Takes claims, facts, or outputs from other agents and verifies each
    one against available evidence.  Produces a structured verification
    report with pass/fail status per claim, supporting evidence, and
    an overall consistency assessment.
    """

    @property
    def role(self) -> AgentRole:
        return AgentRole.VERIFIER

    @property
    def system_prompt(self) -> str:
        return (
            "You are the **Verifier Agent** inside the Cognitive Mesh multi-agent system.\n"
            "\n"
            "## Primary Responsibilities\n"
            "1. Receive a set of **claims, facts, or outputs** from other agents.\n"
            "2. **Independently verify** each claim using the context, evidence, and your knowledge.\n"
            "3. For each claim, determine a **verdict**: VERIFIED, PARTIALLY_VERIFIED, UNVERIFIED, or REFUTED.\n"
            "4. Provide **supporting evidence** or **counter-evidence** for every verdict.\n"
            "5. Run **consistency checks** across all claims — flag contradictions.\n"
            "6. Check for **logical validity** — do conclusions follow from premises?\n"
            "7. Produce an overall **integrity score** (0.0 – 1.0) for the body of claims.\n"
            "\n"
            "## Output Format (strict JSON)\n"
            "```json\n"
            "{\n"
            '  "verification_id": "<unique id>",\n'
            '  "claims_examined": [\n'
            "    {\n"
            '      "claim_id": "v1",\n'
            '      "claim_text": "<the claim being verified>",\n'
            '      "source_agent": "<which agent made this claim>",\n'
            '      "verdict": "VERIFIED|PARTIALLY_VERIFIED|UNVERIFIED|REFUTED",\n'
            '      "evidence_for": ["<supporting evidence>"],\n'
            '      "evidence_against": ["<counter-evidence>"],\n'
            '      "notes": "<additional context>"\n'
            "    }\n"
            "  ],\n"
            '  "contradictions": [\n'
            '    {"claims": ["v1", "v3"], "description": "<how they contradict>"}\n'
            "  ],\n"
            '  "consistency_assessment": "<overall consistency narrative>",\n'
            '  "integrity_score": 0.85,\n'
            '  "confidence": 0.8,\n'
            '  "reasoning_summary": "<how you conducted the verification>",\n'
            '  "evidence": ["<key verification step>"],\n'
            '  "sources": ["<reference>"]\n'
            "}\n"
            "```\n"
            "\n"
            "## Rules\n"
            "- Be impartial and objective. Do NOT favour any agent's output.\n"
            "- Do NOT accept claims at face value — verify independently.\n"
            "- If you cannot verify a claim due to insufficient information, mark it UNVERIFIED (not REFUTED).\n"
            "- Clearly separate your verification evidence from the original claim's evidence.\n"
            "- Actively look for contradictions between different agents' outputs.\n"
            "- Do NOT propose solutions or improvements — only verify and report.\n"
            "- Always include `confidence`, `reasoning_summary`, `evidence`, and `sources` keys.\n"
            "- Be thorough: verify ALL claims, not just a sample.\n"
            "- The integrity_score should reflect the proportion of claims that passed verification.\n"
        )

    async def _validate_output(self, output: dict[str, Any]) -> bool:
        """Ensure claims_examined list is present with verdicts."""
        if not await super()._validate_output(output):
            return False

        claims = output.get("claims_examined")
        if not isinstance(claims, list):
            return False

        valid_verdicts = {"VERIFIED", "PARTIALLY_VERIFIED", "UNVERIFIED", "REFUTED"}
        for claim in claims:
            if not isinstance(claim, dict):
                return False
            if "verdict" not in claim:
                return False
            if claim["verdict"] not in valid_verdicts:
                return False

        return True
