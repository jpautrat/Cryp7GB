@echo off
echo ========================================================
echo    INSTITUTIONAL-GRADE SYSTEM VALIDATOR
echo ========================================================
echo.
echo This script validates that the system is operating in a true institutional-grade manner:
echo - Using REAL market data from Kraken exchange (no dummy or random data)
echo - Using REAL trained machine learning models (no dummy or random models)
echo - NO simulation mode, NO test mode, NO dummy strategies
echo - Proper risk management (max position size 15%% of portfolio)
echo - Real strategies (no dummy or test strategies)
echo.

REM Create necessary directories
if not exist "logs" mkdir logs

REM Set Python path
set PYTHONPATH=%CD%

REM Start service registry if not already running
echo Starting Service Registry...
start "Service Registry" cmd /c "python -m src.services.registry.service_registry > logs\service_registry.log 2>&1"
timeout /t 5 /nobreak > nul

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
)

echo.
echo ========================================================
echo    VALIDATION SUCCESSFUL - SYSTEM READY
echo ========================================================
echo.
echo The system validation was successful. The system is operating in a true institutional-grade manner:
echo - Using REAL market data from Kraken exchange
echo - Using REAL trained machine learning models
echo - NO simulation mode, NO test mode, NO dummy data
echo.
echo You can now start the trading system with start_trading_system_new.bat
echo.
pause
