@echo off
echo ========================================================
echo    INSTITUTIONAL-GRADE CRYPTO TRADING SYSTEM
echo           SYSTEM STATUS CHECKER
echo ========================================================
echo.

REM Set Python path
set PYTHONPATH=%CD%

REM Run the status checker
python check_system_status_fixed.py

echo.
pause
