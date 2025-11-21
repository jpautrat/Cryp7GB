@echo off
echo ========================================================
echo    INSTITUTIONAL-GRADE CRYPTO TRADING SYSTEM
echo           IMPROVED SYSTEM CONTROLLER
echo ========================================================
echo.
echo This controller will:
echo - Monitor all system services
echo - Automatically restart crashed services
echo - Maintain system stability
echo.

REM Set Python path
set PYTHONPATH=%CD%

REM Create logs directory if it doesn't exist
if not exist "logs" mkdir logs

REM Start the system controller
echo Starting improved system controller...
python simple_system_controller_improved.py

echo.
echo System controller stopped.
echo.
pause
