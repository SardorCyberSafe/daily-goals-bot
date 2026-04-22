@echo off
chcp 65001 > nul
title 📋 Kunlik Maqsadlar Bot
cd /d "%~dp0"

cls
echo.
echo ╔══════════════════════════════════════════════════╗
echo ║     📋 Kunlik Maqsadlar Telegram Bot            ║
echo ║     Daily Goals Telegram Bot                    ║
echo ╚══════════════════════════════════════════════════╝
echo.

REM Python bor-yo'qligini tekshirish
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python topilmadi!
    echo.
    echo 📥 Python yuklab oling: https://python.org/downloads
    echo.
    echo ▶ Install qilgandan song:
    echo    pip install python-telegram-bot
    echo.
    pause
    exit /b 1
)

REM Telegram bot kutubxonasini tekshirish
python -c "import telegram" >nul 2>&1
if errorlevel 1 (
    echo 📦 Telegram bot kutubxonasini o'rnatish...
    pip install python-telegram-bot
    echo.
)

REM Bot fayli bor-yo'qligini tekshirish
if not exist "goals_bot.py" (
    echo ❌ goals_bot.py topilmadi!
    echo Ushbu papkada goals_bot.py fayli bolishi kerak.
    pause
    exit /b 1
)

echo ✅ Hammasi tayyor!
echo.
echo 🚀 Bot ishga tushmoqda...
echo 📋 To'xtatish uchun Ctrl+C bosing
echo.
echo ═══════════════════════════════════════════════════
echo.

python goals_bot.py

if errorlevel 1 (
    echo.
    echo ❌ Xatolik yuz berdi!
    echo 📄 bot.log faylini tekshiring
    pause
)
