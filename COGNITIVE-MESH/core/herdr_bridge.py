"""
Herdr Bridge: Programmatic interface between Cognitive Mesh Ultimate and herdr terminal runtime.
Enables spawning, monitoring, and controlling agent panes via herdr's IPC socket API.
"""

from __future__ import annotations

import asyncio
import httpx
import structlog
from typing import Any, Dict, List, Optional

logger = structlog.get_logger(__name__)


class HerdrBridge:
    """Interface to communicate with herdr terminal runtime daemon and manage agent panes."""

    def __init__(self, socket_url: str = "http://127.0.0.1:8192"):
        self.socket_url = socket_url
        self.client = httpx.AsyncClient(base_url=socket_url, timeout=10.0)

    async def check_health(self) -> bool:
        """Check if herdr server is reachable."""
        try:
            response = await self.client.get("/api/health")
            return response.status_code == 200
        except Exception as e:
            logger.warning("herdr server not reachable", error=str(e))
            return False

    async def spawn_worker_pane(self, worker_name: str, command: str) -> Dict[str, Any]:
        """Spawn a new isolated worker pane in herdr."""
        try:
            response = await self.client.post(
                "/api/panes/spawn",
                json={"name": worker_name, "command": command}
            )
            response.raise_for_status()
            data = response.json()
            logger.info("Spawned herdr worker pane", worker=worker_name, data=data)
            return data
        except Exception as e:
            logger.error("Failed to spawn herdr worker pane", worker=worker_name, error=str(e))
            return {"status": "error", "message": str(e)}

    async def list_panes(self) -> List[Dict[str, Any]]:
        """List all active agent panes in herdr."""
        try:
            response = await self.client.get("/api/panes")
            response.raise_for_status()
            return response.json().get("panes", [])
        except Exception as e:
            logger.error("Failed to list herdr panes", error=str(e))
            return []

    async def close(self):
        await self.client.aclose()
