"""Safe file operations manager for agent workspace interaction."""
from __future__ import annotations

from pathlib import Path
from typing import Any, List, Optional


class FileManager:
    """Safe file manager restricted within a root workspace."""

    def __init__(self, root_dir: str | Path = ".") -> None:
        self.root_dir = Path(root_dir).resolve()

    def _resolve_path(self, path: str | Path) -> Path:
        p = (self.root_dir / path).resolve()
        if not str(p).startswith(str(self.root_dir)):
            raise PermissionError(f"Access denied outside workspace: {path}")
        return p

    def read_file(self, path: str | Path) -> str:
        p = self._resolve_path(path)
        return p.read_text(encoding="utf-8")

    def write_file(self, path: str | Path, content: str) -> None:
        p = self._resolve_path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")

    def list_files(self, sub_dir: str | Path = ".") -> List[str]:
        p = self._resolve_path(sub_dir)
        if not p.exists():
            return []
        return [str(item.relative_to(self.root_dir)) for item in p.rglob("*") if item.is_file()]
