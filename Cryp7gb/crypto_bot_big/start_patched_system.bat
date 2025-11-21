@echo off
echo ========================================================
echo    INSTITUTIONAL-GRADE CRYPTO TRADING SYSTEM
echo           PATCHED SYSTEM STARTER
echo ========================================================
echo.
echo This script will:
echo - Apply patches to use the simple message bus instead of Kafka
echo - Fix import paths
echo - Start all services with proper dependencies
echo - Monitor and restart crashed services
echo.

REM Set Python path
set PYTHONPATH=%CD%

REM Install required packages
echo Installing required packages...
pip install aiokafka aiohttp fastapi uvicorn torch scikit-learn pandas numpy python-dotenv msgpack pyyaml psutil

REM Start the patched system
echo Starting patched system...
python start_patched_system.py

echo.
echo System stopped.
echo.
pause
