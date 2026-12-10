"""
Live Autonomous Feature Builder Script (`build_new_feature_live.py`).
Commands the 58-agent swarm to design and build a brand-new production module live.
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

root_dir = Path(__file__).resolve().parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from core.feature_generator import AutonomousFeatureGenerator


async def main() -> None:
    print("================================================================")
    print("   COGNITIVE MESH — LIVE AUTONOMOUS FEATURE BUILDER             ")
    print("================================================================")

    generator = AutonomousFeatureGenerator(workspace_dir=root_dir.parent)

    feature_name = "SelfHealingRouter"
    specification = (
        "Build a robust Python module named 'SelfHealingRouter' that automatically detects "
        "LLM provider timeouts, triggers fallback models, and logs error telemetry."
    )

    print(f"\n[Feature Builder] Commanding 58-agent swarm to build '{feature_name}'...")
    success = await generator.build_and_integrate_feature(feature_name, specification)

    if success:
        print(f"\n✨ Successfully built, tested, and integrated '{feature_name}' module into the codebase!")
        print(f"📁 Created file: COGNITIVE-MESH/core/{feature_name.lower()}_module.py")
    else:
        print(f"\n⚠️ Feature generation for '{feature_name}' did not pass validation checks.")


if __name__ == "__main__":
    asyncio.run(main())
