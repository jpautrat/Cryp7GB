@echo off
echo ========================================================
echo    STOPPING LIVE TRADING SYSTEM
echo ========================================================
echo.
echo WARNING: This will stop all trading activities immediately.
echo.
set /p CONFIRM=Type 'STOP' to confirm and stop the trading system: 

if /i NOT "%CONFIRM%"=="STOP" (
    echo System shutdown cancelled.
    goto :EOF
)

echo.
echo Stopping all services...
echo.

echo Stopping System Controller...
taskkill /F /FI "WINDOWTITLE eq System Controller*" > nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo [OK] System Controller stopped.
) else (
    echo [INFO] System Controller was not running.
)

echo Stopping Web Service...
taskkill /F /FI "WINDOWTITLE eq Web Service*" > nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo [OK] Web Service stopped.
) else (
    echo [INFO] Web Service was not running.
)

echo Stopping API Gateway...
taskkill /F /FI "WINDOWTITLE eq API Gateway*" > nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo [OK] API Gateway stopped.
) else (
    echo [INFO] API Gateway was not running.
)

echo Stopping Execution Service...
taskkill /F /FI "WINDOWTITLE eq Execution Service*" > nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo [OK] Execution Service stopped.
) else (
    echo [INFO] Execution Service was not running.
)

echo Stopping Strategy Service...
taskkill /F /FI "WINDOWTITLE eq Strategy Service*" > nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo [OK] Strategy Service stopped.
) else (
    echo [INFO] Strategy Service was not running.
)

echo Stopping Portfolio Service...
taskkill /F /FI "WINDOWTITLE eq Portfolio Service*" > nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo [OK] Portfolio Service stopped.
) else (
    echo [INFO] Portfolio Service was not running.
)

echo Stopping Risk Service...
taskkill /F /FI "WINDOWTITLE eq Risk Service*" > nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo [OK] Risk Service stopped.
) else (
    echo [INFO] Risk Service was not running.
)

echo Stopping Model Service...
taskkill /F /FI "WINDOWTITLE eq Model Service*" > nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo [OK] Model Service stopped.
) else (
    echo [INFO] Model Service was not running.
)

echo Stopping Feature Service...
taskkill /F /FI "WINDOWTITLE eq Feature Service*" > nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo [OK] Feature Service stopped.
) else (
    echo [INFO] Feature Service was not running.
)

echo Stopping Market Data Service...
taskkill /F /FI "WINDOWTITLE eq Market Data Service*" > nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo [OK] Market Data Service stopped.
) else (
    echo [INFO] Market Data Service was not running.
)

echo Stopping Message Bus...
taskkill /F /FI "WINDOWTITLE eq Message Bus*" > nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo [OK] Message Bus stopped.
) else (
    echo [INFO] Message Bus was not running.
)

echo Stopping Service Registry...
taskkill /F /FI "WINDOWTITLE eq Service Registry*" > nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo [OK] Service Registry stopped.
) else (
    echo [INFO] Service Registry was not running.
)

echo.
echo ========================================================
echo    LIVE TRADING SYSTEM STOPPED
echo ========================================================
echo.
echo All trading services have been stopped.
echo.
echo To restart the trading system, run:
echo start_trading_system.bat
echo.
echo Press any key to exit...
pause > nul
