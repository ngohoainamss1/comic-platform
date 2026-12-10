@echo off
TITLE Antigravity CLI Dual-Tab Collaboration Launcher
echo ========================================================
echo Khoi chay He thong Hop tac 2 Tab Antigravity CLI
echo ========================================================
cd /d "%~dp0"
echo Tab 1: Kien truc su / Lap ke hoach (Architect)
start cmd /k "python run_agent_tab.py architect --role ""Lead_Architect_and_Planner"""
echo Tab 2: Lap trinh vien / Thuc thi (Developer)
start cmd /k "python run_agent_tab.py developer --role ""Senior_Developer_and_Code_Executor"""
echo ========================================================
echo Ca 2 tab da duoc khoi chay trong cac cua so rieng biet!
echo Giao tiep thong qua COGNITIVE-MESH/data/agent_bus.db
echo ========================================================
pause
