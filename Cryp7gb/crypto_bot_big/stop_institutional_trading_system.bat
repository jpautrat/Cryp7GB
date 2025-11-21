@echo off
echo.
echo ========================================================================
echo STOPPING INSTITUTIONAL-GRADE CRYPTOCURRENCY TRADING SYSTEM
echo ========================================================================
echo.

REM Kill all Python processes related to the trading system
echo Stopping all trading system processes...

REM Find and kill all cmd.exe processes with trading system service names
taskkill /F /FI "WINDOWTITLE eq Service Registry*" /T 2>nul
taskkill /F /FI "WINDOWTITLE eq Message Bus*" /T 2>nul
taskkill /F /FI "WINDOWTITLE eq Market Data Service*" /T 2>nul
taskkill /F /FI "WINDOWTITLE eq Model Service*" /T 2>nul
taskkill /F /FI "WINDOWTITLE eq Strategy Service*" /T 2>nul
taskkill /F /FI "WINDOWTITLE eq Risk Service*" /T 2>nul
taskkill /F /FI "WINDOWTITLE eq Portfolio Service*" /T 2>nul
taskkill /F /FI "WINDOWTITLE eq Execution Service*" /T 2>nul
taskkill /F /FI "WINDOWTITLE eq API Gateway*" /T 2>nul
taskkill /F /FI "WINDOWTITLE eq Web Service*" /T 2>nul
taskkill /F /FI "WINDOWTITLE eq System Monitor*" /T 2>nul
taskkill /F /FI "WINDOWTITLE eq System Controller*" /T 2>nul

echo.
echo ========================================================================
echo INSTITUTIONAL-GRADE CRYPTOCURRENCY TRADING SYSTEM STOPPED SUCCESSFULLY
echo ========================================================================
echo.

REM Keep the window open
pause
