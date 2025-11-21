@echo off
echo.
echo Running System Integration Test for Institutional Crypto Trading System
echo.

REM Create necessary directories
if not exist "logs" mkdir logs
if not exist "static" mkdir static

REM Set Python path
set PYTHONPATH=%CD%

REM Run the system integration test
python src/tests/test_system_integration.py

echo.
echo System Integration Test completed
echo.

pause
