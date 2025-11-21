@echo off
echo ========================================================
echo    INSTITUTIONAL-GRADE CRYPTO TRADING SYSTEM
echo                COMPREHENSIVE STARTUP
echo ========================================================
echo.
echo This system is designed to operate EXCLUSIVELY with:
echo - REAL market data (no dummy or random data)
echo - REAL trained models (no dummy or random models)
echo - LIVE trading mode only (no simulation or test modes)
echo - Proper risk management (max position size 15%% of portfolio)
echo.

REM Step 1: Fix import paths
echo Step 1: Fixing import paths...
python fix_all_import_paths_comprehensive.py
echo.

REM Step 2: Install required packages
echo Step 2: Installing required packages...
pip install fastapi uvicorn aiohttp numpy pandas torch scikit-learn python-dotenv pydantic aiodns asyncio msgpack pyyaml psutil sqlalchemy asyncpg influxdb-client
echo.

REM Step 3: Set Python path to include the project root
echo Step 3: Setting Python path...
set PYTHONPATH=%CD%
echo.

REM Step 4: Create necessary directories
echo Step 4: Creating necessary directories...
if not exist "logs" mkdir logs
if not exist "data" mkdir data
if not exist "data\models" mkdir data\models
if not exist "data\versions" mkdir data\versions
if not exist "data\lifecycle" mkdir data\lifecycle
echo.

REM Step 5: Start the system
echo Step 5: Starting trading system components...
echo.

REM Start service registry first
echo Starting Service Registry...
start "Service Registry" cmd /c "python -m src.services.registry.service_registry > logs\service_registry.log 2>&1"
timeout /t 5 /nobreak > nul

REM Start simple message bus (no Kafka dependency)
echo Starting Simple Message Bus...
start "Simple Message Bus" cmd /c "python -m src.infrastructure.simple_message_bus > logs\simple_message_bus.log 2>&1"
timeout /t 3 /nobreak > nul

REM Start market data service
echo Starting Market Data Service...
start "Market Data Service" cmd /c "python -m src.services.market_data.market_data_service > logs\market_data_service.log 2>&1"
timeout /t 3 /nobreak > nul

REM Start model service
echo Starting Model Service...
start "Model Service" cmd /c "python -m src.services.model.model_service > logs\model_service.log 2>&1"
timeout /t 3 /nobreak > nul

REM Start risk service
echo Starting Risk Service...
start "Risk Service" cmd /c "python -m src.services.risk.risk_service > logs\risk_service.log 2>&1"
timeout /t 3 /nobreak > nul

REM Start portfolio service
echo Starting Portfolio Service...
start "Portfolio Service" cmd /c "python -m src.services.portfolio.portfolio_service > logs\portfolio_service.log 2>&1"
timeout /t 3 /nobreak > nul

REM Start strategy service
echo Starting Strategy Service...
start "Strategy Service" cmd /c "python -m src.services.strategy.strategy_service > logs\strategy_service.log 2>&1"
timeout /t 3 /nobreak > nul

REM Start execution service in live mode
echo Starting Execution Service in LIVE MODE...
start "Execution Service" cmd /c "python -m src.services.execution.execution_service --live true --require_approval false > logs\execution_service.log 2>&1"
timeout /t 3 /nobreak > nul

REM Start API gateway
echo Starting API Gateway...
start "API Gateway" cmd /c "python -m src.services.api_gateway.api_gateway_service > logs\api_gateway.log 2>&1"
timeout /t 3 /nobreak > nul

REM Start web service
echo Starting Web Service...
start "Web Service" cmd /c "python -m src.services.web.web_service > logs\web_service.log 2>&1"
timeout /t 3 /nobreak > nul

REM Start system monitor
echo Starting System Monitor...
start "System Monitor" cmd /c "python -m src.services.monitor.monitor_service > logs\monitor_service.log 2>&1"
timeout /t 3 /nobreak > nul

REM Start system controller
echo Starting System Controller...
start "System Controller" cmd /c "python -m src.core.system_controller > logs\system_controller.log 2>&1"
timeout /t 3 /nobreak > nul

echo.
echo ========================================================
echo    SYSTEM STARTUP COMPLETE
echo ========================================================
echo.
echo The institutional-grade crypto trading system is now running.
echo.
echo Web interface: http://localhost:8509
echo API Gateway: http://localhost:8508
echo.
echo To check system status, run:
echo check_system_status_comprehensive.bat
echo.
echo To validate the system, run:
echo validate_system_comprehensive.bat
echo.
echo Press any key to exit this window (services will continue running)...
pause > nul
