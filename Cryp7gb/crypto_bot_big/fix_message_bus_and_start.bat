@echo off
echo ========================================================
echo    INSTITUTIONAL-GRADE CRYPTO TRADING SYSTEM
echo           MESSAGE BUS FIXER AND STARTER
echo ========================================================
echo.
echo This script will:
echo - Fix the message bus issue by patching the microservice class
echo - Fix import paths
echo - Set environment variables to use the simple message bus
echo - Start the system with the patched controller
echo.

REM Set Python path
set PYTHONPATH=%CD%

REM Set environment variable to use simple message bus
set USE_SIMPLE_MESSAGE_BUS=true

REM Create logs directory if it doesn't exist
if not exist "logs" mkdir logs

REM Install required packages
echo Installing required packages...
pip install aiokafka aiohttp fastapi uvicorn torch scikit-learn pandas numpy python-dotenv msgpack pyyaml psutil

REM Fix import paths
echo Fixing import paths...
python fix_all_import_paths_comprehensive.py

REM Fix message bus issue
echo Fixing message bus issue...
python fix_message_bus_issue.py

REM Start the patched system
echo Starting patched system...
python start_patched_system.py

echo.
echo System stopped.
echo.
pause
