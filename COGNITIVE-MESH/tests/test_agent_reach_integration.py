import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pytest
from integrations.agent_reach_integration import CognitiveMeshAgentReachBridge

def test_agent_reach_integration_status():
    bridge = CognitiveMeshAgentReachBridge()
    status = bridge.get_status()
    assert status["integrated"] is True
    assert "repo_path" in status

def test_agent_reach_execution():
    bridge = CognitiveMeshAgentReachBridge()
    res = bridge.execute_query("test query")
    assert isinstance(res, dict)
    assert "success" in res
