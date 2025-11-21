@echo off
echo ========================================================
echo    EMERGENCY STOP - LIVE TRADING SYSTEM
echo ========================================================
echo.
echo EMERGENCY SHUTDOWN IN PROGRESS...
echo.

echo Immediately stopping all trading services...

taskkill /F /FI "WINDOWTITLE eq System Controller*" > nul 2>&1
taskkill /F /FI "WINDOWTITLE eq Web Service*" > nul 2>&1
taskkill /F /FI "WINDOWTITLE eq API Gateway*" > nul 2>&1
taskkill /F /FI "WINDOWTITLE eq Execution Service*" > nul 2>&1
taskkill /F /FI "WINDOWTITLE eq Strategy Service*" > nul 2>&1
taskkill /F /FI "WINDOWTITLE eq Portfolio Service*" > nul 2>&1
taskkill /F /FI "WINDOWTITLE eq Risk Service*" > nul 2>&1
taskkill /F /FI "WINDOWTITLE eq Model Service*" > nul 2>&1
taskkill /F /FI "WINDOWTITLE eq Feature Service*" > nul 2>&1
taskkill /F /FI "WINDOWTITLE eq Market Data Service*" > nul 2>&1
taskkill /F /FI "WINDOWTITLE eq Message Bus*" > nul 2>&1
taskkill /F /FI "WINDOWTITLE eq Service Registry*" > nul 2>&1

echo.
echo ========================================================
echo    EMERGENCY STOP COMPLETED
echo ========================================================
echo.
echo All trading services have been forcefully terminated.
echo.
echo To restart the trading system, run:
echo start_trading_system.bat
echo.
echo Press any key to exit...
pause > nul
