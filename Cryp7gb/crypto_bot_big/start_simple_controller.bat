@echo off
echo ========================================================
echo    STARTING SIMPLE SYSTEM CONTROLLER
echo ========================================================
echo.
echo This script starts a simplified version of the system controller
echo that doesn't rely on the infrastructure module.
echo.

REM Set Python path to include the project root
set PYTHONPATH=%CD%

REM Start the simple system controller
echo Starting Simple System Controller...
python simple_system_controller.py

echo.
echo Simple System Controller stopped.
echo.
pause
