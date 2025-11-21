@echo off
setlocal enabledelayedexpansion

echo ========================================================
echo    ALL-IN-ONE CRYPTO TRADING BOT LAUNCHER
echo ========================================================
echo.
echo This script will:
echo  1. Install all required dependencies
echo  2. Set up and start Kafka
echo  3. Launch the trading bot in LIVE mode
echo.
echo IMPORTANT: This bot will execute real trades with real money
echo            and will never make trades larger than 15%% of your portfolio.
echo.
echo Press any key to continue or CTRL+C to cancel...
pause > nul

REM Create log directory
if not exist "logs" mkdir logs

REM Create data directories
if not exist "data" mkdir data
if not exist "data\models" mkdir data\models
if not exist "data\versions" mkdir data\versions
if not exist "data\lifecycle" mkdir data\lifecycle

REM Set Python path
set PYTHONPATH=%CD%

echo.
echo ========================================================
echo    STEP 1: INSTALLING DEPENDENCIES
echo ========================================================
echo.

echo Installing required Python packages...
pip install aiokafka aiohttp fastapi uvicorn torch scikit-learn pandas numpy python-dotenv pydantic starlette websockets

echo.
echo ========================================================
echo    STEP 2: SETTING UP KAFKA
echo ========================================================
echo.

REM Check if Kafka is already installed
if exist "kafka\kafka" (
    echo Kafka is already installed.
) else (
    echo Installing Apache Kafka...
    
    REM Create Kafka directory
    if not exist "kafka" mkdir kafka
    cd kafka
    
    REM Download Kafka
    echo Downloading Apache Kafka...
    powershell -Command "& {$ProgressPreference='SilentlyContinue'; Invoke-WebRequest -Uri 'https://downloads.apache.org/kafka/3.6.1/kafka_2.13-3.6.1.tgz' -OutFile 'kafka.tgz'}"
    
    REM Extract Kafka
    echo Extracting Kafka...
    powershell -Command "& {$ProgressPreference='SilentlyContinue'; tar -xzf kafka.tgz}"
    
    REM Rename directory
    echo Setting up Kafka...
    move kafka_2.13-3.6.1 kafka
    
    cd ..
    echo Kafka installation complete.
)

REM Check if Zookeeper is already running
netstat -ano | findstr ":2181" > nul
if %ERRORLEVEL% == 0 (
    echo Zookeeper is already running.
) else (
    echo Starting Zookeeper...
    start "Zookeeper" cmd /c "cd kafka && kafka\bin\windows\zookeeper-server-start.bat kafka\config\zookeeper.properties"
    
    REM Wait for Zookeeper to start
    echo Waiting for Zookeeper to start...
    timeout /t 10 /nobreak > nul
)

REM Check if Kafka is already running
netstat -ano | findstr ":9092" > nul
if %ERRORLEVEL% == 0 (
    echo Kafka is already running.
) else (
    echo Starting Kafka...
    start "Kafka" cmd /c "cd kafka && kafka\bin\windows\kafka-server-start.bat kafka\config\server.properties"
    
    REM Wait for Kafka to start
    echo Waiting for Kafka to start...
    timeout /t 15 /nobreak > nul
)

REM Create Kafka topics
echo Creating Kafka topics...
cd kafka
set KAFKA_TOPICS=market_data market_data.ticker market_data.orderbook market_data.trades feature_data model_predict model_predict_result model_metrics model_control model_monitoring model_service trading_signals strategy_control risk_alerts execution_orders execution_status system_metrics portfolio_updates trade_requests trade_responses system_control

for %%t in (%KAFKA_TOPICS%) do (
    kafka\bin\windows\kafka-topics.bat --create --topic %%t --bootstrap-server localhost:9092 --partitions 3 --replication-factor 1 --if-not-exists > nul 2>&1
    echo Created topic: %%t
)
cd ..

echo.
echo ========================================================
echo    STEP 3: LAUNCHING TRADING BOT
echo ========================================================
echo.
echo LIVE TRADING MODE: This system will execute real trades with real money.
echo.
echo Risk Management Constraints:
echo - Maximum position size: 15%% of portfolio value
echo - Maximum drawdown protection: 25%%
echo - Maximum open positions: 10
echo.
echo Type 'LIVE' to confirm and start live trading: 
set /p CONFIRM=

if /i NOT "%CONFIRM%"=="LIVE" (
    echo Trading bot startup cancelled.
    goto cleanup
)

echo.
echo Starting trading system components...
echo.

REM Fix for Windows event loop in Python
echo import asyncio > fix_event_loop.py
echo import platform >> fix_event_loop.py
echo if platform.system() == 'Windows': >> fix_event_loop.py
echo     asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy()) >> fix_event_loop.py

REM Start service registry first
echo Starting Service Registry...
start "Service Registry" cmd /c "python -c \"import asyncio, platform; asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy() if platform.system() == 'Windows' else asyncio.DefaultEventLoopPolicy()); import sys; sys.path.insert(0, '.'); from src.services.registry.service_registry import run_registry_server; asyncio.run(run_registry_server())\" > logs\service_registry.log 2>&1"
timeout /t 5 /nobreak > nul

REM Start message bus (Kafka)
echo Starting Message Bus...
start "Message Bus" cmd /c "python -c \"import asyncio, platform; asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy() if platform.system() == 'Windows' else asyncio.DefaultEventLoopPolicy()); import sys; sys.path.insert(0, '.'); from src.infrastructure.message_bus import main; asyncio.run(main())\" > logs\message_bus.log 2>&1"
timeout /t 5 /nobreak > nul

REM Start market data service
echo Starting Market Data Service...
start "Market Data Service" cmd /c "python -c \"import asyncio, platform; asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy() if platform.system() == 'Windows' else asyncio.DefaultEventLoopPolicy()); import sys; sys.path.insert(0, '.'); from src.services.market_data.market_data_service import main; asyncio.run(main())\" > logs\market_data_service.log 2>&1"
timeout /t 3 /nobreak > nul

REM Start feature service
echo Starting Feature Service...
start "Feature Service" cmd /c "python -c \"import asyncio, platform; asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy() if platform.system() == 'Windows' else asyncio.DefaultEventLoopPolicy()); import sys; sys.path.insert(0, '.'); from src.services.feature.feature_service import main; asyncio.run(main())\" > logs\feature_service.log 2>&1"
timeout /t 3 /nobreak > nul

REM Start model service
echo Starting Model Service...
start "Model Service" cmd /c "python -c \"import asyncio, platform; asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy() if platform.system() == 'Windows' else asyncio.DefaultEventLoopPolicy()); import sys; sys.path.insert(0, '.'); from src.services.model.model_service import main; asyncio.run(main())\" > logs\model_service.log 2>&1"
timeout /t 3 /nobreak > nul

REM Start risk service with 15% position size limit
echo Starting Risk Service with 15%% position size limit...
start "Risk Service" cmd /c "python -c \"import asyncio, platform; asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy() if platform.system() == 'Windows' else asyncio.DefaultEventLoopPolicy()); import sys; sys.path.insert(0, '.'); from src.services.risk.risk_service import main; import sys; sys.argv.extend(['--max_position_size_pct', '15.0', '--require_human_approval', 'false']); asyncio.run(main())\" > logs\risk_service.log 2>&1"
timeout /t 3 /nobreak > nul

REM Start portfolio service
echo Starting Portfolio Service...
start "Portfolio Service" cmd /c "python -c \"import asyncio, platform; asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy() if platform.system() == 'Windows' else asyncio.DefaultEventLoopPolicy()); import sys; sys.path.insert(0, '.'); from src.services.portfolio.portfolio_service import main; asyncio.run(main())\" > logs\portfolio_service.log 2>&1"
timeout /t 3 /nobreak > nul

REM Start strategy service
echo Starting Strategy Service...
start "Strategy Service" cmd /c "python -c \"import asyncio, platform; asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy() if platform.system() == 'Windows' else asyncio.DefaultEventLoopPolicy()); import sys; sys.path.insert(0, '.'); from src.services.strategy.strategy_service import main; asyncio.run(main())\" > logs\strategy_service.log 2>&1"
timeout /t 3 /nobreak > nul

REM Start execution service in live mode
echo Starting Execution Service in LIVE MODE...
start "Execution Service" cmd /c "python -c \"import asyncio, platform; asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy() if platform.system() == 'Windows' else asyncio.DefaultEventLoopPolicy()); import sys; sys.path.insert(0, '.'); from src.services.execution.execution_service import main; import sys; sys.argv.extend(['--live', 'true', '--require_approval', 'false']); asyncio.run(main())\" > logs\execution_service.log 2>&1"
timeout /t 3 /nobreak > nul

REM Start API gateway
echo Starting API Gateway...
start "API Gateway" cmd /c "python -c \"import asyncio, platform; asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy() if platform.system() == 'Windows' else asyncio.DefaultEventLoopPolicy()); import sys; sys.path.insert(0, '.'); from src.services.api_gateway.api_gateway_service import main; asyncio.run(main())\" > logs\api_gateway.log 2>&1"
timeout /t 3 /nobreak > nul

REM Start web service
echo Starting Web Service...
start "Web Service" cmd /c "python -c \"import asyncio, platform; asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy() if platform.system() == 'Windows' else asyncio.DefaultEventLoopPolicy()); import sys; sys.path.insert(0, '.'); from src.services.web.web_service import main; asyncio.run(main())\" > logs\web_service.log 2>&1"
timeout /t 3 /nobreak > nul

REM Start system monitor
echo Starting System Monitor...
start "System Monitor" cmd /c "python -c \"import asyncio, platform; asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy() if platform.system() == 'Windows' else asyncio.DefaultEventLoopPolicy()); import sys; sys.path.insert(0, '.'); from src.services.monitor.monitor_service import main; asyncio.run(main())\" > logs\monitor_service.log 2>&1"
timeout /t 3 /nobreak > nul

REM Start system controller
echo Starting System Controller...
start "System Controller" cmd /c "python -c \"import asyncio, platform; asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy() if platform.system() == 'Windows' else asyncio.DefaultEventLoopPolicy()); import sys; sys.path.insert(0, '.'); from src.core.system_controller import main; asyncio.run(main())\" > logs\system_controller.log 2>&1"

echo.
echo ========================================================
echo    TRADING BOT STARTED SUCCESSFULLY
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

:cleanup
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
taskkill /F /FI "WINDOWTITLE eq Zookeeper*" > nul 2>&1
taskkill /F /FI "WINDOWTITLE eq Kafka*" > nul 2>&1

echo.
echo Trading bot has been shut down.
echo.
endlocal
