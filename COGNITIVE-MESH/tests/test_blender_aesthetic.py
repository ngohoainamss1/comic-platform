import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pytest
from core.blender_aesthetic_engine import BlenderAestheticEngine

def test_aesthetic_engine_moods():
    engine = BlenderAestheticEngine()
    
    zen_code = engine.get_cinematic_setup_code("zen_temple")
    assert "Filmic" in zen_code
    assert "Cinematic_Key_Light" in zen_code
    
    cyber_code = engine.get_cinematic_setup_code("cyberpunk")
    assert "Filmic" in cyber_code
    assert "Cinematic_Fill_Light" in cyber_code
