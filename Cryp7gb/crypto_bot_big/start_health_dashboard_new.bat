@echo off
echo.
echo Starting System Health Dashboard for Institutional Crypto Trading System
echo.

REM Create necessary directories
if not exist "logs" mkdir logs
if not exist "static" mkdir static

REM Set Python path to include the project root
set PYTHONPATH=%CD%

REM Start the service registry if not already running
start "Service Registry" cmd /c "python -m src.services.registry.service_registry"

REM Wait for service registry to start
timeout /t 5 /nobreak > nul

REM Start the system health dashboard
python -m src.services.monitor.system_health_dashboard

echo.
echo System Health Dashboard stopped
echo.

pause
