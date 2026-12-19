@echo off
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
set CRAWLER_DEFER_WEB_UPDATE=1
set CRAWLER_CHAPTER_WORKERS=64
set CRAWLER_IMAGE_WORKERS=256
set CRAWLER_SCAN_WORKERS=32
title VinaReader Web Control Center
echo ========================================================
echo   VINAREADER LOCAL WEB DASHBOARD & CRAWLER CENTER
echo ========================================================
echo Đang khởi động Web Server tại http://127.0.0.1:8765 ...
start http://127.0.0.1:8765
python scripts\crawler\web_dashboard.py
pause
