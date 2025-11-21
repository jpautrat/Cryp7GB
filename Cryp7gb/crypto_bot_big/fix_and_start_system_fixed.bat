@echo off
echo ========================================================
echo    INSTITUTIONAL-GRADE CRYPTO TRADING SYSTEM
echo           SYSTEM STARTUP SCRIPT
echo ========================================================
echo.

REM Create necessary directories
if not exist "logs" mkdir logs
if not exist "data" mkdir data
if not exist "data\models" mkdir data\models
if not exist "data\versions" mkdir data\versions
if not exist "data\lifecycle" mkdir data\lifecycle

REM Install required packages
echo Installing required packages...
pip install aiokafka aiohttp fastapi uvicorn torch scikit-learn pandas numpy python-dotenv msgpack pyyaml psutil

REM Set Python path to include the project root
set PYTHONPATH=%CD%

echo.
echo Fixing import paths...
echo.
python fix_all_import_paths_comprehensive.py

echo.
echo Starting improved system controller...
echo.
python simple_system_controller_improved.py

echo.
echo System controller stopped.
echo.
pause
