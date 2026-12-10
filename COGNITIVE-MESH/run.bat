@echo off
TITLE Cognitive Mesh Ultimate Launcher
color 0A
cls
echo ==================================================
echo      COGNITIVE MESH ULTIMATE — LAUNCHER          
echo ==================================================
echo.
cd /d "%~dp0"
echo Thư mục hiện tại: %CD%
echo.
echo Chon che do su dung:
echo [1] Chay Demo E2E (demo.py)
echo [2] Chay Benchmark Runner (benchmark_runner.py)
echo [3] Dat cau hoi nhanh (Single Query)
echo [4] Kiem tra ket noi Health Check
echo.
set /p choice="Nhap lua chon cua ban (1-4): "

if "%choice%"=="1" (
    python demo.py
    pause
) else if "%choice%"=="2" (
    python benchmark_runner.py
    pause
) else if "%choice%"=="3" (
    set /p query="Nhap cau hoi cua ban: "
    python main.py "%query%"
    pause
) else if "%choice%"=="4" (
    python main.py --health
    pause
) else (
    echo Lua chon khong hop le!
    pause
)
