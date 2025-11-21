@echo off
echo ========================================================
echo    INSTITUTIONAL-GRADE CRYPTO TRADING SYSTEM
echo           COMPREHENSIVE FIXER AND STARTER
echo ========================================================
echo.
echo This script will:
echo - Fix the message bus issue by using the simple message bus
echo - Fix the aiodns issue on Windows
echo - Enable development mode for easier testing
echo - Start all services with proper dependencies
echo.

REM Set Python path
set PYTHONPATH=%CD%

REM Set environment variables
set USE_SIMPLE_MESSAGE_BUS=true
set DEVELOPMENT_MODE=true
set PYTHONASYNCIODEBUG=1

REM Create logs directory if it doesn't exist
if not exist "logs" mkdir logs

REM Install required packages
echo Installing required packages...
pip install aiokafka aiohttp fastapi uvicorn torch scikit-learn pandas numpy python-dotenv msgpack pyyaml psutil

REM Run the comprehensive fixer and starter
echo Starting comprehensive fixer and starter...
python fix_all_issues_and_start.py

echo.
echo System stopped.
echo.
pause
