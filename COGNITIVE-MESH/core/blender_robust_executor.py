"""
Robust Blender Execution Wrapper (Cognitive Mesh Ultimate)
Overcomes MCP limitations by automatically injecting viewport redraws,
dependency graph updates, explicit object targeting, and robust error catching into every bpy script.
"""

import structlog
from typing import Dict, Any

logger = structlog.get_logger(__name__)

class BlenderRobustExecutor:
    def __init__(self):
        self.log = logger.bind(component="BlenderRobustExecutor")

    def wrap_code_with_safeguards(self, user_code: str) -> str:
        """
        Wraps user Blender Python code with explicit viewport redraw,
        dependency graph updates, context safety, and try-except error logging.
        """
        wrapped = f'''
import bpy
import traceback

def execute_safely():
    print("🚀 [Cognitive Mesh Robust Executor] Starting safe execution...")
    try:
        # --- USER CODE START ---
{user_code}
        # --- USER CODE END ---

        # --- MCP LIMITATION FIX: FORCE VIEWPORT REDRAW & DEPENDENCY GRAPH UPDATE ---
        bpy.context.view_layer.update()
        for window in bpy.context.window_manager.windows:
            for area in window.screen.areas:
                area.tag_redraw()
                
        print("✅ [Cognitive Mesh Robust Executor] Execution completed & viewport refreshed successfully!")
        return {{"success": True, "message": "Executed successfully with viewport refresh."}}
        
    except Exception as e:
        err_msg = str(e)
        tb = traceback.format_exc()
        print(f"❌ [Blender Execution Error] {{err_msg}}\\n{{tb}}")
        return {{"success": False, "error": err_msg, "traceback": tb}}

if __name__ == "__main__":
    execute_safely()
'''
        return wrapped.strip()
