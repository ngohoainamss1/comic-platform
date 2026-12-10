---
trigger: always_on
description: >
  Mandatory system rule for Cognitive Mesh Ultimate: All 4 hybrid distributed workers
  (Roundtable, MCTS Optimizer, Meta-Updater, Knowledge Consolidator) must ALWAYS be launched
  and maintained as 4 separate, distinct background tasks so they are fully visible and parallel.
---

# 👑 System Rule: Explicit 4-Worker Parallel Execution

For all enterprise swarm operations in Cognitive Mesh Ultimate:
1. **Never group workers into a single silent script**: Each of the 4 hybrid distributed workers (`swarm_evolution_roundtable.py`, `run_mcts_evolution.py`, `run_meta_updater.py`, `run_knowledge_consolidator.py`) must be spawned as an independent background task.
2. **Full Visibility**: The user must be able to verify all 4 distinct background tasks running simultaneously in the task manager.
3. **Zero Compromise**: Strict adherence to the 102+ Pro Max Agent enterprise command chain.
