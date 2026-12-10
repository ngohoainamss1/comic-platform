"""
Autonomous Feature Generator & System Upgrader (`feature_generator.py`).
Commands the 48+ agent swarm to design, write, test, and integrate brand-new high-value
software features into the Cognitive Mesh ecosystem autonomously.
"""

from __future__ import annotations

import asyncio
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional
import structlog
import httpx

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


class AutonomousFeatureGenerator:
    """Commands the multi-agent swarm to build and integrate brand-new system capabilities."""

    def __init__(self, workspace_dir: str | Path = ".") -> None:
        self.workspace = Path(workspace_dir).resolve()
        self._api_base = settings.base_url.rstrip("/")
        if self._api_base.endswith("/v1"):
            self._api_base = self._api_base[:-3]
        self._api_key = settings.api_key
        self._model = settings.model_id
        self._log = logger.bind(component="AutonomousFeatureGenerator")

    async def build_and_integrate_feature(self, feature_name: str, specification: str) -> bool:
        """Autonomously design, code, test, and integrate a brand-new feature module."""
        self._log.info("feature_gen.start", feature=feature_name)

        from core.meta_brain import MetaBrain
        from core.scheduler import Scheduler
        from core.agent_factory import AgentFactory
        from core.state_manager import StateManager
        from core.orchestrator import Orchestrator

        brain = MetaBrain(api_base=self._api_base, api_key=self._api_key, model=self._model)
        scheduler = Scheduler(max_concurrency=6)
        factory = AgentFactory(api_base=self._api_base, api_key=self._api_key, model=self._model)
        state_mgr = StateManager(db_path=self.workspace / "COGNITIVE-MESH" / "data" / "feature_gen.db")

        orch = Orchestrator(
            brain,
            scheduler,
            factory,
            state_mgr,
            max_backtrack_attempts=3,
            consensus_threshold=0.85,
            verification_pass_threshold=0.75,
        )
        await orch.initialize()

        prompt = (
            f"Autonomous 48-Agent Swarm Feature Generation Task.\n"
            f"Feature Name: {feature_name}\n"
            f"Specification: {specification}\n\n"
            f"Design and implement a complete, production-grade Python module for this feature. "
            f"Return the complete python code inside a ```python ... ``` markdown block."
        )

        try:
            result = await orch.process(prompt)
            completion = result.output

            if "```python" in completion:
                code_block = completion.split("```python")[1].split("```")[0].strip()
            elif "```" in completion:
                code_block = completion.split("```")[1].split("```")[0].strip()
            else:
                code_block = completion.strip()

            if not code_block or len(code_block) < 30:
                return False

            # Save as new module in COGNITIVE-MESH/core/
            target_file = self.workspace / "COGNITIVE-MESH" / "core" / f"{feature_name.lower()}_module.py"
            target_file.write_text(code_block, encoding="utf-8")
            self._log.info("feature_gen.file_created", path=str(target_file))

            # Validate with pytest
            res = _run_hidden([sys.executable, "-m", "pytest", "COGNITIVE-MESH/tests/"], capture_output=True, text=True)
            if res.returncode == 0:
                self._log.info("feature_gen.success_and_verified", feature=feature_name)
                return True
            else:
                self._log.warning("feature_gen.test_failed_removing", feature=feature_name)
                if target_file.exists():
                    target_file.unlink()
                return False

        except Exception as exc:
            self._log.error("feature_gen.error", error=str(exc))
            return False
        finally:
            await orch.shutdown()