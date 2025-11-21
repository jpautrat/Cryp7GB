@echo off
echo ========================================================
echo    INSTITUTIONAL-GRADE CRYPTO TRADING SYSTEM
echo           FIXED SYSTEM CONTROLLER
echo ========================================================
echo.
echo This controller will:
echo - Use the simple message bus instead of Kafka
echo - Assign specific ports to each service
echo - Monitor all system services
echo - Automatically restart crashed services
echo - Maintain system stability
echo.

REM Set Python path
set PYTHONPATH=%CD%

REM Create logs directory if it doesn't exist
if not exist "logs" mkdir logs

REM Install required packages
echo Installing required packages...
pip install aiokafka aiohttp fastapi uvicorn torch scikit-learn pandas numpy python-dotenv msgpack pyyaml psutil

REM Fix import paths
echo Fixing import paths...
python fix_all_import_paths_comprehensive.py

REM Start the system controller
echo Starting fixed system controller...
python fixed_system_controller.py

echo.
echo System controller stopped.
echo.
pause
