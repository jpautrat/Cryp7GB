@echo off
echo ========================================================
echo    INSTITUTIONAL-GRADE SYSTEM VALIDATION
echo ========================================================
echo.
echo This validator ensures the system is using:
echo - REAL market data (no dummy or random data)
echo - REAL trained models (no dummy or random models)
echo - LIVE trading mode only (no simulation or test modes)
echo - Proper risk management (max position size 15%% of portfolio)
echo.

REM Set Python path to include the project root
set PYTHONPATH=%CD%

REM Install required packages if not already installed
echo Installing required packages...
pip install aiohttp torch numpy pandas

REM Run the system validator
echo Running system validator...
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
echo    VALIDATION SUCCESSFUL
echo ========================================================
echo.
echo The system is operating in a true institutional-grade manner.
echo All components are using real data, real models, and operating in live trading mode.
echo.

pause
