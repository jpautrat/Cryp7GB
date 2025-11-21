@echo off
echo.
echo ========================================================================
echo STARTING INSTITUTIONAL-GRADE CRYPTOCURRENCY TRADING SYSTEM
echo ========================================================================
echo.

REM Set Python path to include the project root
set PYTHONPATH=%CD%

REM Create necessary directories
if not exist "logs" mkdir logs
if not exist "data" mkdir data
if not exist "data\models" mkdir data\models
if not exist "data\versions" mkdir data\versions
if not exist "data\lifecycle" mkdir data\lifecycle

REM Install required packages if needed
echo Checking required packages...
python -c "import torch, ccxt, fastapi, uvicorn, asyncio, aiohttp, pandas, numpy, sqlalchemy" 2>nul
if %errorlevel% neq 0 (
    echo Installing required packages...
    pip install torch ccxt fastapi uvicorn aiohttp pandas numpy sqlalchemy asyncpg aiokafka python-dotenv msgpack pyyaml psutil
)

REM Step 1: Apply event loop patch for Windows
echo.
echo Step 1: Applying event loop patch for Windows...
python -c "import sys, asyncio; sys.path.insert(0, '.'); from src.infrastructure.event_loop_patch import apply_event_loop_patch; apply_event_loop_patch()"
if %errorlevel% neq 0 (
    echo Error applying event loop patch
    exit /b 1
)
echo Event loop patch applied successfully

REM Step 2: Initialize models
echo.
echo Step 2: Initializing models...
python init_models.py
if %errorlevel% neq 0 (
    echo Error initializing models
    exit /b 1
)
echo Models initialized successfully

REM Step 3: Start service registry first
echo.
echo Step 3: Starting service registry...
start "Service Registry" cmd /c "python -m src.services.registry.service_registry > logs\service_registry.log 2>&1"
timeout /t 5 /nobreak > nul

REM Step 4: Start message bus
echo.
echo Step 4: Starting message bus...
start "Message Bus" cmd /c "python -m src.infrastructure.message_bus > logs\message_bus.log 2>&1"
timeout /t 5 /nobreak > nul

REM Step 5: Start market data service with event loop patch
echo.
echo Step 5: Starting market data service...
start "Market Data Service" cmd /c "python -c \"import sys, asyncio; sys.path.insert(0, '.'); from src.infrastructure.event_loop_patch import apply_event_loop_patch; apply_event_loop_patch(); import sys; sys.path.insert(0, '.'); from src.services.market_data.market_data_service import main; asyncio.run(main())\" > logs\market_data_service.log 2>&1"
timeout /t 5 /nobreak > nul

REM Step 6: Start model service
echo.
echo Step 6: Starting model service...
start "Model Service" cmd /c "python -m src.services.model.model_service > logs\model_service.log 2>&1"
timeout /t 5 /nobreak > nul

REM Step 7: Start strategy service
echo.
echo Step 7: Starting strategy service...
start "Strategy Service" cmd /c "python -m src.services.strategy.strategy_service > logs\strategy_service.log 2>&1"
timeout /t 3 /nobreak > nul

REM Step 8: Start risk service
echo.
echo Step 8: Starting risk service...
start "Risk Service" cmd /c "python -m src.services.risk.risk_service > logs\risk_service.log 2>&1"
timeout /t 3 /nobreak > nul

REM Step 9: Start portfolio service
echo.
echo Step 9: Starting portfolio service...
start "Portfolio Service" cmd /c "python -m src.services.portfolio.portfolio_service > logs\portfolio_service.log 2>&1"
timeout /t 3 /nobreak > nul

REM Step 10: Start execution service in live mode
echo.
echo Step 10: Starting execution service in LIVE MODE...
start "Execution Service" cmd /c "python -m src.services.execution.execution_service --live true --require_approval false > logs\execution_service.log 2>&1"
timeout /t 3 /nobreak > nul

REM Step 11: Start API gateway
echo.
echo Step 11: Starting API gateway...
start "API Gateway" cmd /c "python -m src.services.api_gateway.api_gateway_service > logs\api_gateway.log 2>&1"
timeout /t 3 /nobreak > nul

REM Step 12: Start web service
echo.
echo Step 12: Starting web service...
start "Web Service" cmd /c "python -m src.services.web.web_service > logs\web_service.log 2>&1"
timeout /t 3 /nobreak > nul

REM Step 13: Start system monitor
echo.
echo Step 13: Starting system monitor...
start "System Monitor" cmd /c "python -m src.services.monitor.monitor_service > logs\monitor_service.log 2>&1"
timeout /t 3 /nobreak > nul

REM Step 14: Start system controller
echo.
echo Step 14: Starting system controller...
start "System Controller" cmd /c "python -m src.core.system_controller > logs\system_controller.log 2>&1"
timeout /t 3 /nobreak > nul

echo.
echo ========================================================================
echo INSTITUTIONAL-GRADE CRYPTOCURRENCY TRADING SYSTEM STARTED SUCCESSFULLY
echo ========================================================================
echo.
echo The system is now running in LIVE trading mode with real market data.
echo All services are running in separate windows.
echo.
echo Web interface is available at: http://localhost:8000
echo API Gateway is available at: http://localhost:8080
echo.
echo To stop the system, run stop_trading_system.bat or close all windows.
echo.

REM Keep the window open
pause
