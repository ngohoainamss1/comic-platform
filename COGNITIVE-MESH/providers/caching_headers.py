"""
Advanced Prompt Caching Headers (`caching_headers.py`).
Injects native prompt caching headers into API requests for maximum proxy cache hits.
"""

from __future__ import annotations

from typing import Any, Dict


def get_caching_headers(api_key: str) -> Dict[str, str]:
    """Return headers configured with prompt caching support."""
    return {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "X-Enable-Prompt-Caching": "true",
        "Cache-Control": "max-age=604800",
    }
