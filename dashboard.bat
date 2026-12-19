@echo off
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
title VinaReader Web Control Center
echo ========================================================
echo   VINAREADER LOCAL WEB DASHBOARD & CRAWLER CENTER
echo ========================================================
echo Đang khởi động Web Server tại http://127.0.0.1:8765 ...
start http://127.0.0.1:8765
python scripts\crawler\web_dashboard.py
pause
