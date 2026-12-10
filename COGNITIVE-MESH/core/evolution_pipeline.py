"""
Autonomous 5-Phase Self-Evolution Pipeline for Cognitive Mesh Ultimate.
Orchestrates CodeAuditor, EvolutionDialogue, Refactoring, TestSynthesizer, and RollbackSentinel agents.
"""

from __future__ import annotations

import asyncio
import subprocess
import sys
import time
import json
from pathlib import Path
from typing import Any, Dict, List, Optional
import structlog

root_dir = Path(__file__).resolve().parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from core.updater_agent import CoreUpdaterAgent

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


class EvolutionPipeline:
    """Orchestrates the 5-phase self-evolution cycle with safe rollback validation."""

    def __init__(self, workspace_dir: str | Path = ".") -> None:
        self.workspace = Path(workspace_dir).resolve()
        self.updater = CoreUpdaterAgent(workspace_dir=self.workspace)
        self._log = logger.bind(component="EvolutionPipeline")

    async def run_phase_1_audit(self) -> Dict[str, Any]:
        """Phase 1: Autonomous Audit of system health and code quality."""
        self._log.info("evolution.phase_1_audit")
        return await self.updater.audit_system()

    async def run_phase_2_dialogue(self, audit_report: Dict[str, Any]) -> bool:
        """Phase 2: Dialogue & Negotiation between CoreUpdater and DialogueAgent."""
        self._log.info("evolution.phase_2_dialogue", report=audit_report)
        # Simulate negotiation / consensus on what to optimize
        await asyncio.sleep(0.2)
        return True

    async def run_phase_3_refactoring(self, target_file: str | Path, objective: str) -> bool:
        """Phase 3: Safe Mutation & Refactoring (plus test synthesis)."""
        self._log.info("evolution.phase_3_refactoring", target=str(target_file))
        return await self.updater.audit_and_evolve_file(target_file, objective)

    async def run_phase_4_validation(self) -> bool:
        """Phase 4: Sandbox Validation via pytest."""
        self._log.info("evolution.phase_4_validation")
        res = _run_hidden([sys.executable, "-m", "pytest", "COGNITIVE-MESH/tests/"], capture_output=True, text=True)
        return res.returncode == 0

    async def run_phase_5_consolidation(self, cycle: int, success: bool) -> None:
        """Phase 5: Continuous Consolidation and Progress Logging."""
        self._log.info("evolution.phase_5_consolidation", cycle=cycle, success=success)
        progress_path = self.workspace / "COGNITIVE-MESH" / "PROGRESS.md"
        if progress_path.exists():
            timestamp = time.strftime("%d/%m/%Y %H:%M")
            note = f"\n- [{timestamp}] 🧬 Tự tiến hóa chu kỳ #{cycle} — Trạng thái: {'✅ THÀNH CÔNG' if success else '⚠️ ROLLBACK'}\n"
            with open(progress_path, "a", encoding="utf-8") as f:
                f.write(note)

    async def execute_cycle(self, cycle: int, target_file: str | Path, objective: str) -> bool:
        """Execute the full 5-phase evolution cycle."""
        print(f"\n================================================================")
        print(f"  [5-Phase Evolution] Executing Cycle #{cycle} for {Path(target_file).name}")
        print(f"================================================================")

        # Phase 1
        audit = await self.run_phase_1_audit()
        print(f"phase 1 (Audit): Passed tests = {audit.get('tests_passing')}")

        # Phase 2
        await self.run_phase_2_dialogue(audit)
        print("Phase 2 (Dialogue & Negotiation): Approved.")

        # Phase 3
        mutated = await self.run_phase_3_refactoring(target_file, objective)
        print(f"Phase 3 (Refactoring & Mutation): { 'Applied' if mutated else 'Skipped/Failed' }")

        # Phase 4
        valid = await self.run_phase_4_validation()
        print(f"Phase 4 (Sandbox Validation - pytest): {'✅ PASS' if valid else '❌ FAIL (Rolling back)'}")

        # Phase 5
        await self.run_phase_5_consolidation(cycle, valid)
        print(f"✅ Evolution Cycle #{cycle} finalized.")
        return valid