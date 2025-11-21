@echo off
echo.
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

REM Set Python path to include the project root
set PYTHONPATH=%CD%

echo Starting Service Registry...
start "Service Registry" cmd /c "python src/services/registry/service_registry.py"

REM Wait for service registry to start
timeout /t 5 /nobreak > nul

echo Running comprehensive system validation...
python validate_system.py

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo ========================================================
    echo    VALIDATION FAILED - SYSTEM CANNOT START
    echo ========================================================
    echo.
    echo The system validation failed. The system cannot start because it is not operating in a true institutional-grade manner.
    echo Please check the logs for more information.
    echo.
) else (
    echo.
    echo ========================================================
    echo    VALIDATION PASSED - SYSTEM READY
    echo ========================================================
    echo.
    echo The system validation passed. The system is operating in a true institutional-grade manner.
    echo You can now start the trading system.
    echo.
)

pause
