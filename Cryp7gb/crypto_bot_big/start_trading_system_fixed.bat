@echo off
echo ========================================================
echo    LIVE CRYPTO TRADING SYSTEM LAUNCHER
echo ========================================================
echo.
echo LIVE TRADING MODE: This system will execute real trades with real money.
echo.
echo Risk Management Constraints:
echo - Maximum position size: 15%% of portfolio value
echo - Maximum drawdown protection: 25%%
echo - Maximum open positions: 10
echo.
echo Press CTRL+C at any time to stop the system.
echo.
echo Do you want to start the LIVE trading system?
echo.
set /p CONFIRM=Type 'LIVE' to confirm and start live trading:

if /i NOT "%CONFIRM%"=="LIVE" (
    echo System startup cancelled.
    goto :EOF
)

echo.
echo Starting trading system components...
echo.

REM Create necessary directories
if not exist "logs" mkdir logs
if not exist "data" mkdir data
if not exist "data\models" mkdir data\models
if not exist "data\versions" mkdir data\versions
if not exist "data\lifecycle" mkdir data\lifecycle

REM Install required packages
echo Installing required packages...
pip install -r requirements.txt

REM Set Python path
set PYTHONPATH=%CD%

REM Step 1: Apply event loop patch for Windows
echo.
echo Applying event loop patch for Windows...
python -c "import sys, asyncio; sys.path.insert(0, '.'); from src.infrastructure.event_loop_patch import ensure_patched; ensure_patched()"
if %errorlevel% neq 0 (
    echo Error applying event loop patch
    exit /b 1
)
echo Event loop patch applied successfully

REM Step 2: Initialize models
echo.
echo Initializing models...
python init_models.py
if %errorlevel% neq 0 (
    echo Error initializing models
    exit /b 1
)
echo Models initialized successfully

REM Start service registry first
echo Starting Service Registry...
start "Service Registry" cmd /c "python src\services\registry\service_registry.py > logs\service_registry.log 2>&1"
timeout /t 5 /nobreak > nul

REM Start message bus (Kafka)
echo Starting Message Bus...
start "Message Bus" cmd /c "python src\infrastructure\message_bus.py > logs\message_bus.log 2>&1"
timeout /t 5 /nobreak > nul

REM Start market data service with event loop patch
echo Starting Market Data Service...
start "Market Data Service" cmd /c "python -c \"import sys, asyncio; sys.path.insert(0, '.'); from src.infrastructure.event_loop_patch import ensure_patched; ensure_patched(); import sys; sys.path.insert(0, '.'); from src.services.market_data.market_data_service import main; asyncio.run(main())\" > logs\market_data_service.log 2>&1"
timeout /t 5 /nobreak > nul

REM Start feature service
echo Starting Feature Service...
start "Feature Service" cmd /c "python src\services\feature\feature_service.py > logs\feature_service.log 2>&1"
timeout /t 3 /nobreak > nul

REM Start model service
echo Starting Model Service...
start "Model Service" cmd /c "python src\services\model\model_service.py > logs\model_service.log 2>&1"
timeout /t 3 /nobreak > nul

REM Start risk service with 15% position size limit
echo Starting Risk Service with 15%% position size limit...
start "Risk Service" cmd /c "python src\services\risk\risk_service.py --max_position_size_pct 15.0 --require_human_approval false > logs\risk_service.log 2>&1"
timeout /t 3 /nobreak > nul

REM Start portfolio service
echo Starting Portfolio Service...
start "Portfolio Service" cmd /c "python src\services\portfolio\portfolio_service.py > logs\portfolio_service.log 2>&1"
timeout /t 3 /nobreak > nul

REM Start strategy service
echo Starting Strategy Service...
start "Strategy Service" cmd /c "python src\services\strategy\strategy_service.py > logs\strategy_service.log 2>&1"
timeout /t 3 /nobreak > nul

REM Start execution service in live mode
echo Starting Execution Service in LIVE MODE...
start "Execution Service" cmd /c "python src\services\execution\execution_service.py --live true --require_approval false > logs\execution_service.log 2>&1"
timeout /t 3 /nobreak > nul

REM Start API gateway
echo Starting API Gateway...
start "API Gateway" cmd /c "python src\services\api_gateway\api_gateway_service.py > logs\api_gateway.log 2>&1"
timeout /t 3 /nobreak > nul

REM Start web service
echo Starting Web Service...
start "Web Service" cmd /c "python src\services\web\web_service.py > logs\web_service.log 2>&1"
timeout /t 3 /nobreak > nul

REM Start system monitor
echo Starting System Monitor...
start "System Monitor" cmd /c "python src\services\monitor\monitor_service.py > logs\monitor_service.log 2>&1"
timeout /t 3 /nobreak > nul

REM Start system controller
echo Starting System Controller...
start "System Controller" cmd /c "python src\core\system_controller.py > logs\system_controller.log 2>&1"

echo.
echo ========================================================
echo    LIVE TRADING SYSTEM STARTED
echo ========================================================
echo.
echo The LIVE trading system is now running with the following constraints:
echo - Maximum position size: 15%% of portfolio value
echo - Maximum drawdown protection: 25%%
echo - Maximum open positions: 10
echo - LIVE TRADING ENABLED - REAL TRADES WILL BE EXECUTED
echo.
echo Web interface available at: http://localhost:8080
echo API Gateway available at: http://localhost:8000
echo.
echo Log files are being written to the 'logs' directory.
echo.
echo Press any key to stop all services and shut down the system...
pause > nul

echo.
echo Stopping all services...
taskkill /F /FI "WINDOWTITLE eq Service Registry*" > nul 2>&1
taskkill /F /FI "WINDOWTITLE eq Message Bus*" > nul 2>&1
taskkill /F /FI "WINDOWTITLE eq Market Data Service*" > nul 2>&1
taskkill /F /FI "WINDOWTITLE eq Feature Service*" > nul 2>&1
taskkill /F /FI "WINDOWTITLE eq Model Service*" > nul 2>&1
taskkill /F /FI "WINDOWTITLE eq Risk Service*" > nul 2>&1
taskkill /F /FI "WINDOWTITLE eq Portfolio Service*" > nul 2>&1
taskkill /F /FI "WINDOWTITLE eq Strategy Service*" > nul 2>&1
taskkill /F /FI "WINDOWTITLE eq Execution Service*" > nul 2>&1
taskkill /F /FI "WINDOWTITLE eq API Gateway*" > nul 2>&1
taskkill /F /FI "WINDOWTITLE eq Web Service*" > nul 2>&1
taskkill /F /FI "WINDOWTITLE eq System Monitor*" > nul 2>&1
taskkill /F /FI "WINDOWTITLE eq System Controller*" > nul 2>&1

echo.
echo Trading system has been shut down.
echo.
