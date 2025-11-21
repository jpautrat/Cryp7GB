@echo off
echo ========================================================
echo    FIX AND START INSTITUTIONAL-GRADE TRADING SYSTEM
echo ========================================================
echo.
echo This script will:
echo 1. Install all required dependencies
echo 2. Fix all import paths in Python files
echo 3. Start the trading system
echo.
echo Press any key to continue or Ctrl+C to cancel...
pause > nul

REM Step 1: Install all dependencies
echo.
echo Step 1: Installing all dependencies...
echo.
call install_all_dependencies.bat

REM Step 2: Fix all import paths
echo.
echo Step 2: Fixing all import paths...
echo.
python fix_all_import_paths.py

REM Step 3: Set Python path
echo.
echo Step 3: Setting Python path...
echo.
set PYTHONPATH=%CD%

REM Step 4: Start the system
echo.
echo Step 4: Starting the trading system...
echo.

REM Create necessary directories
if not exist "logs" mkdir logs
if not exist "data" mkdir data
if not exist "data\models" mkdir data\models
if not exist "data\versions" mkdir data\versions
if not exist "data\lifecycle" mkdir data\lifecycle

REM Start service registry first
echo Starting Service Registry...
start "Service Registry" cmd /c "python -m src.services.registry.service_registry > logs\service_registry.log 2>&1"
timeout /t 5 /nobreak > nul

REM Start message bus (Kafka)
echo Starting Message Bus...
start "Message Bus" cmd /c "python -m src.infrastructure.message_bus > logs\message_bus.log 2>&1"
timeout /t 5 /nobreak > nul

REM Start market data service
echo Starting Market Data Service...
start "Market Data Service" cmd /c "python -m src.services.market_data.market_data_service > logs\market_data_service.log 2>&1"
timeout /t 3 /nobreak > nul

REM Start feature service
echo Starting Feature Service...
start "Feature Service" cmd /c "python -m src.services.feature.feature_service > logs\feature_service.log 2>&1"
timeout /t 3 /nobreak > nul

REM Start model service
echo Starting Model Service...
start "Model Service" cmd /c "python -m src.services.model.model_service > logs\model_service.log 2>&1"
timeout /t 3 /nobreak > nul

REM Start risk service with 15% position size limit
echo Starting Risk Service with 15%% position size limit...
start "Risk Service" cmd /c "python -m src.services.risk.risk_service --max_position_size_pct 15.0 --require_human_approval false > logs\risk_service.log 2>&1"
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
echo    INSTITUTIONAL-GRADE TRADING SYSTEM STARTED
echo ========================================================
echo.
echo The system is now running in LIVE trading mode with real market data and models.
echo.
echo To monitor the system, use the Simple System Health Dashboard:
echo - Run start_health_dashboard_simple.bat
echo.
echo To check system status:
echo - Run check_system_status_complete.bat
echo.
echo To stop the system:
echo - Run stop_trading_system_complete.bat
echo.

pause
