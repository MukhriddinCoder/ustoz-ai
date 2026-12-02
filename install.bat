@echo off
chcp 65001 >nul
cd /d "%~dp0"

where py >nul 2>nul
if errorlevel 1 (
    echo [X] Python topilmadi. python.org saytidan Python 3.11 ni o'rnating.
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo [*] .venv yaratilmoqda...
    py -3.11 -m venv .venv
    if errorlevel 1 (
        echo [X] .venv yaratib bo'lmadi. Python 3.11 o'rnatilganini tekshiring.
        pause
        exit /b 1
    )
)

echo [*] Kutubxonalar o'rnatilmoqda...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo [X] Kutubxonalarni o'rnatib bo'lmadi.
    pause
    exit /b 1
)

if not exist ".env" (
    copy ".env.example" ".env" >nul
    echo [!] .env fayli yaratildi. Endi uni ochib, BOT_TOKEN va OPENROUTER_API_KEY ni to'ldiring.
)

echo.
echo [OK] O'rnatish tugadi. Keyingi qadam: .env faylini to'ldiring va run.bat ni ishga tushiring.
pause
