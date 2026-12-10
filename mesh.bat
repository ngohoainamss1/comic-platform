@echo off
TITLE Cognitive Mesh Master CLI & Enterprise Swarm

echo [Cognitive Mesh Ultimate] Initializing Enterprise Swarm...
echo -----------------------------------------------------------

REM 1. Start EasyCLIProxyAPI / Mesh Orchestrator
start /b python "%~dp0COGNITIVE-MESH\core\orchestrator.py"

REM 2. Explicit 4-Worker Parallel Execution (Enterprise Swarm Rule)
echo [Swarm] Spawning Worker 1: Swarm Evolution Roundtable...
start /b python "%~dp0COGNITIVE-MESH\swarm_evolution_roundtable.py"

echo [Swarm] Spawning Worker 2: MCTS Evolution Engine...
start /b python "%~dp0COGNITIVE-MESH\run_mcts_evolution.py"

echo [Swarm] Spawning Worker 3: Meta Updater Engine...
start /b python "%~dp0COGNITIVE-MESH\run_meta_updater.py"

echo [Swarm] Spawning Worker 4: Knowledge Consolidator...
start /b python "%~dp0COGNITIVE-MESH\run_knowledge_consolidator.py"

echo -----------------------------------------------------------
echo [Success] All 4 hybrid distributed workers deployed successfully.
echo Launching Master CLI Dashboard...
python "%~dp0COGNITIVE-MESH\mesh.py" %*
