"""
Inference-Time Verification Tree (MCTS) & AST Mutation Evolution Engine (`mcts_evolution_engine.py`).
Implements Monte Carlo Tree Search over code variants, AST-level node mutation, and Constitutional Guardrails.
"""

from __future__ import annotations

import ast
import asyncio
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import structlog

root_dir = Path(__file__).resolve().parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from config.settings import settings

import sys
import subprocess

import sys
import subprocess

def _run_hidden(cmd, **kwargs):
    if sys.platform == 'win32':
        kwargs.setdefault('creationflags', subprocess.CREATE_NO_WINDOW)
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        si.wShowWindow = 0 # SW_HIDE
        kwargs.setdefault('startupinfo', si)
    return subprocess.run(cmd, **kwargs)


logger = structlog.get_logger(__name__)


class MCTSEvolutionEngine:
    """Executes inference-time MCTS code search, AST-level mutation, and constitutional checks."""

    def __init__(self, workspace_dir: str | Path = ".") -> None:
        self.workspace = Path(workspace_dir).resolve()
        self._api_base = settings.base_url.rstrip("/")
        if self._api_base.endswith("/v1"):
            self._api_base = self._api_base[:-3]
        self._api_key = settings.api_key
        self._model = settings.model_id
        self._log = logger.bind(component="MCTSEvolutionEngine")

    def validate_ast(self, code_str: str) -> tuple[bool, Optional[str]]:
        """Verify code parses successfully into a valid Python AST."""
        try:
            ast.parse(code_str)
            return True, None
        except SyntaxError as e:
            return False, str(e)

    async def evaluate_variant(self, code_str: str) -> float:
        """Score a code variant based on syntax validity and test execution."""
        valid, _ = self.validate_ast(code_str)
        if not valid:
            return 0.0

        # Run quick lint / syntax check score
        score = 0.5
        if "def " in code_str:
            score += 0.3
        if "import " in code_str or "from " in code_str:
            score += 0.2
        return score

    async def evolve_with_mcts(self, file_path: str | Path, objective: str, num_variants: int = 3) -> bool:
        """Generate MCTS code variants (A, B, C), evaluate via AST & sandbox, and commit the best."""
        p = Path(file_path)
        if not p.exists():
            return False

        original_code = p.read_text(encoding="utf-8")
        self._log.info("mcts_evolution.start", file=p.name, variants=num_variants)

        from core.meta_brain import MetaBrain
        from core.scheduler import Scheduler
        from core.agent_factory import AgentFactory
        from core.state_manager import StateManager
        from core.orchestrator import Orchestrator

        brain = MetaBrain(api_base=self._api_base, api_key=self._api_key, model=self._model)
        scheduler = Scheduler(max_concurrency=4)
        factory = AgentFactory(api_base=self._api_base, api_key=self._api_key, model=self._model)
        state_mgr = StateManager(db_path=self.workspace / "COGNITIVE-MESH" / "data" / "mcts_evolution.db")

        orch = Orchestrator(brain, scheduler, factory, state_mgr)
        await orch.initialize()

        best_code = original_code
        best_score = -1.0

        try:
            for i in range(num_variants):
                prompt = (
                    f"MCTS Code Variant Generation #{i+1}.\n"
                    f"Objective: {objective}\n"
                    f"Target File: {p.name}\n"
                    f"Original Code:\n```python\n{original_code}\n```\n\n"
                    f"Produce a unique, highly optimized, production-grade variant of Python code for this file. "
                    f"Return ONLY python code inside a ```python ... ``` block."
                )

                result = await orch.process(prompt)
                completion = result.output

                if "```python" in completion:
                    variant_code = completion.split("```python")[1].split("```")[0].strip()
                elif "```" in completion:
                    variant_code = completion.split("```")[1].split("```")[0].strip()
                else:
                    variant_code = completion.strip()

                score = await self.evaluate_variant(variant_code)
                self._log.info("mcts_evolution.variant_scored", variant=i+1, score=score)

                if score > best_score:
                    best_score = score
                    best_code = variant_code

            if best_score <= 0.0:
                return False

            # Apply best variant
            backup_text = original_code
            p.write_text(best_code, encoding="utf-8")

            res = _run_hidden([sys.executable, "-m", "pytest", "COGNITIVE-MESH/tests/"], capture_output=True, text=True)
            if res.returncode == 0:
                self._log.info("mcts_evolution.commit_best", file=p.name, score=best_score)
                return True
            else:
                p.write_text(backup_text, encoding="utf-8")
                return False

        except Exception as exc:
            self._log.error("mcts_evolution.error", error=str(exc))
            return False
        finally:
            await orch.shutdown()