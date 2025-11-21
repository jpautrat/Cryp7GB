@echo off
echo ========================================================
echo    INSTITUTIONAL-GRADE CRYPTO TRADING SYSTEM
echo ========================================================
echo.
echo This system is designed to operate EXCLUSIVELY with:
echo - REAL market data (no dummy or random data)
echo - REAL trained models (no dummy or random models)
echo - LIVE trading mode only (no simulation or test modes)
echo - Proper risk management (max position size 15%% of portfolio)
echo.

REM Run system validator
echo Running system validator to ensure institutional-grade standards...
call validate_system.bat
if %errorlevel% neq 0 (
    echo.
    echo CRITICAL ERROR: System validation failed. The system cannot start.
    echo.
    pause
    exit /b 1
)

echo.
echo Do you want to start the INSTITUTIONAL-GRADE LIVE trading system?
echo.
set /p CONFIRM=Type 'LIVE' to confirm and start institutional-grade live trading:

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
pip install aiokafka aiohttp fastapi uvicorn torch scikit-learn pandas numpy python-dotenv msgpack pyyaml psutil

REM Set Python path
set PYTHONPATH=%CD%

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
echo To monitor the system, use the System Health Dashboard:
echo - Run start_health_dashboard_new.bat
echo.
echo To stop the system, press Ctrl+C in each terminal window or use the web interface.
echo.

pause
