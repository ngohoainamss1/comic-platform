import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pytest
from core.blender_robust_executor import BlenderRobustExecutor

def test_robust_executor_wrapping():
    executor = BlenderRobustExecutor()
    raw_code = "print('Hello Blender')"
    wrapped = executor.wrap_code_with_safeguards(raw_code)
    
    assert "tag_redraw" in wrapped
    assert "view_layer.update()" in wrapped
    assert "traceback" in wrapped
    assert "print('Hello Blender')" in wrapped
