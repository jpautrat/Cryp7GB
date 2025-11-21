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
echo [1] Fix and Start System (RECOMMENDED - All-in-One Solution)
echo [2] Install All Dependencies
echo [3] Fix All Import Paths
echo [4] Start Trading System
echo [5] Start Simple System Controller
echo [6] Start Simple Health Dashboard
echo [7] Check System Status
echo [8] Stop Trading System
echo [9] View Documentation
echo [0] Exit
echo.
set /p choice=Enter your choice (0-9): 

if "%choice%"=="1" goto fix_and_start
if "%choice%"=="2" goto install_deps
if "%choice%"=="3" goto fix_imports
if "%choice%"=="4" goto start_system
if "%choice%"=="5" goto start_controller
if "%choice%"=="6" goto start_dashboard
if "%choice%"=="7" goto check_status
if "%choice%"=="8" goto stop_system
if "%choice%"=="9" goto view_docs
if "%choice%"=="0" goto exit
goto menu

:fix_and_start
cls
echo Running Fix and Start System (All-in-One Solution)...
call fix_and_start_system.bat
goto menu

:install_deps
cls
echo Installing All Dependencies...
call install_all_dependencies.bat
goto menu

:fix_imports
cls
echo Fixing All Import Paths...
call fix_all_import_paths.bat
goto menu

:start_system
cls
echo Starting Institutional-Grade Crypto Trading System...
call start_trading_system_fixed_imports.bat
goto menu

:start_controller
cls
echo Starting Simple System Controller...
start start_simple_controller.bat
goto menu

:start_dashboard
cls
echo Starting Simple System Health Dashboard...
start start_health_dashboard_simple.bat
goto menu

:check_status
cls
echo Checking System Status...
call check_system_status_complete.bat
goto menu

:stop_system
cls
echo Stopping Institutional-Grade Crypto Trading System...
call stop_trading_system_complete.bat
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
