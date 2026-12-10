import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pytest
from core.blender_procedural_shaders import BlenderProceduralShaders

def test_procedural_shaders_library():
    lib = BlenderProceduralShaders()
    
    jade_code = lib.get_shader_generation_code("jade_marble")
    assert "ShaderNodeBsdfPrincipled" in jade_code
    assert "Procedural_JadeMarble" in jade_code
    
    glass_code = lib.get_shader_generation_code("glass")
    assert "Transmission Weight" in glass_code
    
    metal_code = lib.get_shader_generation_code("brushed_metal")
    assert "Metallic" in metal_code
    
    neon_code = lib.get_shader_generation_code("glowing_neon")
    assert "Emission Strength" in neon_code
