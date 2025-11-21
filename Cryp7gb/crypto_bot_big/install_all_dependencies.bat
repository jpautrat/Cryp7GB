@echo off
echo ========================================================
echo    INSTALLING ALL DEPENDENCIES FOR TRADING SYSTEM
echo ========================================================
echo.
echo This script will install all required dependencies for the trading system.
echo.

REM Install core dependencies
echo Installing core dependencies...
pip install aiokafka aiohttp fastapi uvicorn torch scikit-learn pandas numpy python-dotenv

REM Install serialization and compression libraries
echo Installing serialization and compression libraries...
pip install msgpack pyyaml lz4 python-snappy

REM Install database libraries
echo Installing database libraries...
pip install sqlalchemy asyncpg influxdb-client redis

REM Install monitoring and utility libraries
echo Installing monitoring and utility libraries...
pip install psutil websockets prometheus-client

REM Install testing libraries
echo Installing testing libraries...
pip install pytest pytest-asyncio pytest-cov

echo.
echo All dependencies installed successfully.
echo.
pause
