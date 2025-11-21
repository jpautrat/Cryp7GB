@echo off
echo ========================================================
echo    INSTITUTIONAL-GRADE CRYPTO TRADING SYSTEM
echo           COMPREHENSIVE SYSTEM VALIDATOR
echo ========================================================
echo.
echo This validator ensures the system is operating in a true
echo institutional-grade manner with:
echo - REAL market data (no dummy or random data)
echo - REAL trained models (no dummy or random models)
echo - LIVE trading mode only (no simulation or test modes)
echo - Proper risk management (max position size 15%% of portfolio)
echo.

REM Set Python path
set PYTHONPATH=%CD%

REM Start service registry if not already running
echo Checking if Service Registry is running...
tasklist /FI "WINDOWTITLE eq Service Registry*" 2>NUL | find /i "cmd.exe" >NUL
if %ERRORLEVEL% NEQ 0 (
    echo Starting Service Registry...
    start "Service Registry" cmd /c "python -m src.services.registry.service_registry > logs\service_registry.log 2>&1"
    timeout /t 5 /nobreak > nul
) else (
    echo Service Registry is already running.
)

REM Run system validator
echo Running comprehensive system validation...
python -m src.validation.system_validator

REM Check if validation was successful
if %errorlevel% neq 0 (
    echo.
    echo ========================================================
    echo    VALIDATION FAILED - SYSTEM CANNOT START
    echo ========================================================
    echo.
    echo The system validation failed. The system cannot start because it is not operating in a true institutional-grade manner.
    echo Please check the logs for more information.
    echo.
    pause
    exit /b 1
) else (
    echo.
    echo ========================================================
    echo    VALIDATION SUCCESSFUL
    echo ========================================================
    echo.
    echo The system is operating in a true institutional-grade manner.
    echo All components are using real data, real models, and operating in live trading mode.
    echo The system is ready for institutional-grade trading.
    echo.
    pause
    exit /b 0
)
