@echo off
chcp 65001 >nul
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [X] .venv topilmadi. Avval install.bat faylini ishga tushiring.
    pause
    exit /b 1
)

if not exist ".env" (
    echo [!] .env topilmadi. .env.example dan nusxa oling va to'ldiring.
    echo     copy .env.example .env
    pause
    exit /b 1
)

echo [i] Status sahifasi: http://localhost:10000
echo.
".venv\Scripts\python.exe" bot.py
pause
