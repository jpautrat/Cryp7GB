@echo off
echo.
echo Starting System Health Dashboard for Institutional Crypto Trading System
echo.

REM Create necessary directories
if not exist "logs" mkdir logs
if not exist "static" mkdir static

REM Install required packages if not already installed
echo Installing required packages...
pip install aiohttp fastapi uvicorn websockets python-dotenv

REM Set Python path to include the project root
set PYTHONPATH=%CD%

REM Check if service registry is running
tasklist /FI "WINDOWTITLE eq Service Registry*" 2>NUL | find /i "cmd.exe" >NUL
if %ERRORLEVEL% NEQ 0 (
    echo Service Registry is not running. Starting it now...
    start "Service Registry" cmd /c "python -m src.services.registry.service_registry > logs\service_registry.log 2>&1"
    timeout /t 5 /nobreak > nul
) else (
    echo Service Registry is already running.
)

REM Start the system health dashboard
echo Starting System Health Dashboard...
python -m src.services.monitor.system_health_dashboard

echo.
echo System Health Dashboard stopped
echo.

pause
