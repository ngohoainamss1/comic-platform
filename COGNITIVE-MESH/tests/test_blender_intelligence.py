import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pytest
from core.blender_intelligence_pipeline import BlenderIntelligencePipeline

def test_blender_pipeline_planning():
    pipeline = BlenderIntelligencePipeline()
    plan = pipeline.plan_3d_task("Create a futuristic Zen temple in Blender")
    
    assert plan is not None
    assert plan["status"] == "planned"
    assert len(plan["pipeline_steps"]) == 4

def test_blender_script_generation():
    pipeline = BlenderIntelligencePipeline()
    script = pipeline.generate_smart_bpy_script("Golden Ico Sphere")
    
    assert isinstance(script, str)
    assert "import bpy" in script
    assert "SmartGoldMaterial" in script
