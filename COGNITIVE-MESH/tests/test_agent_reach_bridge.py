import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pytest
from integrations.agent_reach_bridge import AgentReachBridge

def test_agent_reach_search():
    bridge = AgentReachBridge()
    results = bridge.search_internet("Python programming", max_results=2)
    assert isinstance(results, list)
    assert len(results) > 0
    assert "title" in results[0]
    assert "snippet" in results[0]

def test_agent_reach_jina_reader():
    bridge = AgentReachBridge()
    # Test reading example URL or checking method existence
    assert callable(bridge.read_url_to_markdown)
    assert callable(bridge.inspect_github_repo)
