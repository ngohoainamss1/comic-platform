---
name: cognitive-mesh
description: >
  Invoke Cognitive Mesh Ultimate multi-agent orchestration engine directly within Antigravity CLI
  to solve complex tasks using advanced reasoning (ToT, Debate, Reflection, CoVe), hybrid RAG,
  and multi-agent collaboration (CLI-first experience).
---

# Cognitive Mesh Ultimate Skill for Antigravity CLI (CLI-First Edition)

Use this skill whenever the user wants to run multi-agent analysis, reasoning, or orchestration directly inside the terminal without any web UI overhead.

## Available CLI Tools & Scripts

1. **Interactive Terminal REPL (Chat with Context):**
   ```bash
   python .agents/skills/cognitive-mesh/scripts/interactive_cli.py
   # or
   python COGNITIVE-MESH/mesh.py --repl
   ```

2. **Live Multi-Agent Terminal Dashboard:**
   ```bash
   python COGNITIVE-MESH/cli_dashboard.py "Your complex task here"
   # or
   python COGNITIVE-MESH/mesh.py --live
   ```

3. **Single Task Executioner:**
   ```bash
   python .agents/skills/cognitive-mesh/scripts/run_mesh.py "Your prompt here"
   # or
   python COGNITIVE-MESH/mesh.py "Your prompt here"
   ```

4. **Autonomous Self-Evolution Controller & Daemons:**
   ```bash
   # Launch all self-evolution background daemons (Roundtable, MCTS, Meta-Updater, Reasoning)
   python COGNITIVE-MESH/launch_evolution.py --daemon all
   # or via Unified CLI
   python COGNITIVE-MESH/mesh.py --evolve all --daemon

   # Check live status of all evolution engines
   python COGNITIVE-MESH/launch_evolution.py --status
   # or
   python COGNITIVE-MESH/mesh.py --evolve status

   # Run an immediate direct evolution cycle (foreground)
   python COGNITIVE-MESH/launch_evolution.py --cycle all

   # Stop running background evolution daemons
   python COGNITIVE-MESH/launch_evolution.py --stop all
   ```
