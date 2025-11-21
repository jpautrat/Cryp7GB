@echo off
:menu
cls
echo ========================================================
echo    INSTITUTIONAL-GRADE CRYPTO TRADING SYSTEM MANAGER
echo ========================================================
echo.
echo This system is designed to operate EXCLUSIVELY with:
echo - REAL market data (no dummy or random data)
echo - REAL trained models (no dummy or random models)
echo - LIVE trading mode only (no simulation or test modes)
echo - Proper risk management (max position size 15%% of portfolio)
echo.
echo Select an option:
echo.
echo [1] Start Trading System
echo [2] Stop Trading System
echo [3] Check System Status
echo [4] Start Health Dashboard
echo [5] Validate System
echo [6] Check Dependencies
echo [7] View Documentation
echo [8] Exit
echo.
set /p choice=Enter your choice (1-8): 

if "%choice%"=="1" goto start_system
if "%choice%"=="2" goto stop_system
if "%choice%"=="3" goto check_status
if "%choice%"=="4" goto start_dashboard
if "%choice%"=="5" goto validate_system
if "%choice%"=="6" goto check_dependencies
if "%choice%"=="7" goto view_docs
if "%choice%"=="8" goto exit
goto menu

:start_system
cls
echo Starting Institutional-Grade Crypto Trading System...
call start_trading_system_complete.bat
goto menu

:stop_system
cls
echo Stopping Institutional-Grade Crypto Trading System...
call stop_trading_system_complete.bat
goto menu

:check_status
cls
echo Checking System Status...
call check_system_status_complete.bat
goto menu

:start_dashboard
cls
echo Starting System Health Dashboard...
start start_health_dashboard_complete.bat
goto menu

:validate_system
cls
echo Validating System...
call validate_system_complete.bat
goto menu

:check_dependencies
cls
echo Checking Dependencies...
call check_dependencies.bat
goto menu

:view_docs
cls
echo Opening Documentation...
start STARTUP_INSTRUCTIONS.md
goto menu

:exit
echo.
echo Thank you for using the Institutional-Grade Crypto Trading System.
echo.
exit /b 0
