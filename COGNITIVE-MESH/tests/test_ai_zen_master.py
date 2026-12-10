import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pytest
from core.ai_zen_master import AIZenMasterEngine

def test_ai_zen_master_consultation():
    engine = AIZenMasterEngine()
    result = engine.consult_zen_master("Cầu tài lộc bình an", "Phật Tử Minh Tâm")
    
    assert result is not None
    assert result["dharma_name"] == "Phật Tử Minh Tâm"
    assert "quote" in result
    assert "advice" in result
    assert "fortune" in result
    assert result["merit_reward"] == 100

def test_daily_blessings():
    engine = AIZenMasterEngine()
    blessings = engine.get_daily_temple_blessing()
    assert isinstance(blessings, list)
    assert len(blessings) > 0
