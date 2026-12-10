"""
OpenHands-Inspired Autonomous TDD Dev Loop (`dev_loop.py`).
Executes a self-correcting development loop: Code Generation -> Test Execution -> Error Feedback -> Auto-Fix.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional
import structlog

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


class AutonomousDevLoop:
    """Executes Test-Driven Development (TDD) self-correction loops for code generation."""

    def __init__(self, workspace_dir: str | Path = ".") -> None:
        self.workspace = Path(workspace_dir).resolve()
        self._log = logger.bind(component="AutonomousDevLoop")

    def run_tests(self, test_path: str | Path) -> tuple[bool, str]:
        """Run pytest on a given test path and return (success, output)."""
        res = _run_hidden([sys.executable, "-m", "pytest", str(test_path), "-v"], capture_output=True, text=True)
        success = res.returncode == 0
        output = res.stdout if success else res.stderr
        return success, output