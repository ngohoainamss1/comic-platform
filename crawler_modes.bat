@echo off
title VinaReader Power Modes and Crawler Control
color 0b

:MENU
cls
echo ========================================================
echo   VINAREADER - CHON CONG SUAT CAO TRUYEN (10 CHE DO)
echo ========================================================
echo  [1] 🐢 Sieu Nhe (2 Chap / 8 Img) - May yeu / Doc bao
echo  [2] 🍃 Tiet Kiem (4 Chap / 16 Img) - It ton RAM, chay ngam
echo  [3] ⚡ Can Bang (8 Chap / 32 Img) - Muc tieu chuan on dinh
echo  [4] 🚀 Nhanh Vua (12 Chap / 48 Img) - Toi ưu cho laptop 8GB
echo  [5] 🔥 Toc Do Cao (16 Chap / 64 Img) - Hieu suat tot
echo  [6] 🏎️ Sieu Toc (24 Chap / 96 Img) - Tan dung 8 nhan CPU
echo  [7] ⚡ Max Lightning (32 Chap / 128 Img) - Cuc manh
echo  [8] 🌪️ Bao Lua (48 Chap / 192 Img) - Chay het bien do
echo  [9] 🚀 Quantum Speed (64 Chap / 256 Img) - Toc do cuc han
echo  [10] 🎯 Chi Cao Job Pending (Dung cau hinh .env hien tai)
echo  [0] 🚪 Thoat
echo ========================================================
set /p choice="Nhap lua chon cua ban (0-10): "

if "%choice%"=="1" goto MODE1
if "%choice%"=="2" goto MODE2
if "%choice%"=="3" goto MODE3
if "%choice%"=="4" goto MODE4
if "%choice%"=="5" goto MODE5
if "%choice%"=="6" goto MODE6
if "%choice%"=="7" goto MODE7
if "%choice%"=="8" goto MODE8
if "%choice%"=="9" goto MODE9
if "%choice%"=="10" goto MODE10
if "%choice%"=="0" exit
goto MENU

:MODE1
set CRAWLER_CHAPTER_WORKERS=2
set CRAWLER_IMAGE_WORKERS=8
set CRAWLER_AVIF_WORKERS=1
goto RUN

:MODE2
set CRAWLER_CHAPTER_WORKERS=4
set CRAWLER_IMAGE_WORKERS=16
set CRAWLER_AVIF_WORKERS=1
goto RUN

:MODE3
set CRAWLER_CHAPTER_WORKERS=8
set CRAWLER_IMAGE_WORKERS=32
set CRAWLER_AVIF_WORKERS=2
goto RUN

:MODE4
set CRAWLER_CHAPTER_WORKERS=12
set CRAWLER_IMAGE_WORKERS=48
set CRAWLER_AVIF_WORKERS=2
goto RUN

:MODE5
set CRAWLER_CHAPTER_WORKERS=16
set CRAWLER_IMAGE_WORKERS=64
set CRAWLER_AVIF_WORKERS=4
goto RUN

:MODE6
set CRAWLER_CHAPTER_WORKERS=24
set CRAWLER_IMAGE_WORKERS=96
set CRAWLER_AVIF_WORKERS=4
goto RUN

:MODE7
set CRAWLER_CHAPTER_WORKERS=32
set CRAWLER_IMAGE_WORKERS=128
set CRAWLER_AVIF_WORKERS=6
goto RUN

:MODE8
set CRAWLER_CHAPTER_WORKERS=48
set CRAWLER_IMAGE_WORKERS=192
set CRAWLER_AVIF_WORKERS=8
goto RUN

:MODE9
set CRAWLER_CHAPTER_WORKERS=64
set CRAWLER_IMAGE_WORKERS=256
set CRAWLER_AVIF_WORKERS=12
goto RUN

:MODE10
goto RUN_DEFAULT

:RUN
echo.
echo [Power Mode] Da kich hoat cau hinh: %CRAWLER_CHAPTER_WORKERS% Chap Workers x %CRAWLER_IMAGE_WORKERS% Img Workers
echo [Info] Tu dong bo qua truyen ^> 10 chap, su dung 13 bot Telegram.
echo ========================================================
python -u scripts/crawler/sync_manager.py --mode process-jobs
echo.
echo [Hoan thanh phien cao]
pause
goto MENU

:RUN_DEFAULT
echo.
echo [Power Mode] Chay voi cau hinh mac dinh trong .env
echo ========================================================
python -u scripts/crawler/sync_manager.py --mode process-jobs
echo.
echo [Hoan thanh phien cao]
pause
goto MENU
