@echo off
echo ========================================================
echo    STOPPING INSTITUTIONAL-GRADE TRADING SYSTEM
echo ========================================================
echo.

echo Stopping all trading system services...
echo.

REM Stop System Controller
echo Stopping System Controller...
taskkill /FI "WINDOWTITLE eq System Controller*" /F >NUL 2>&1
if %ERRORLEVEL% EQU 0 (
    echo - System Controller stopped
) else (
    echo - System Controller not running
)

REM Stop System Monitor
echo Stopping System Monitor...
taskkill /FI "WINDOWTITLE eq System Monitor*" /F >NUL 2>&1
if %ERRORLEVEL% EQU 0 (
    echo - System Monitor stopped
) else (
    echo - System Monitor not running
)

REM Stop Web Service
echo Stopping Web Service...
taskkill /FI "WINDOWTITLE eq Web Service*" /F >NUL 2>&1
if %ERRORLEVEL% EQU 0 (
    echo - Web Service stopped
) else (
    echo - Web Service not running
)

REM Stop API Gateway
echo Stopping API Gateway...
taskkill /FI "WINDOWTITLE eq API Gateway*" /F >NUL 2>&1
if %ERRORLEVEL% EQU 0 (
    echo - API Gateway stopped
) else (
    echo - API Gateway not running
)

REM Stop Execution Service
echo Stopping Execution Service...
taskkill /FI "WINDOWTITLE eq Execution Service*" /F >NUL 2>&1
if %ERRORLEVEL% EQU 0 (
    echo - Execution Service stopped
) else (
    echo - Execution Service not running
)

REM Stop Strategy Service
echo Stopping Strategy Service...
taskkill /FI "WINDOWTITLE eq Strategy Service*" /F >NUL 2>&1
if %ERRORLEVEL% EQU 0 (
    echo - Strategy Service stopped
) else (
    echo - Strategy Service not running
)

REM Stop Portfolio Service
echo Stopping Portfolio Service...
taskkill /FI "WINDOWTITLE eq Portfolio Service*" /F >NUL 2>&1
if %ERRORLEVEL% EQU 0 (
    echo - Portfolio Service stopped
) else (
    echo - Portfolio Service not running
)

REM Stop Risk Service
echo Stopping Risk Service...
taskkill /FI "WINDOWTITLE eq Risk Service*" /F >NUL 2>&1
if %ERRORLEVEL% EQU 0 (
    echo - Risk Service stopped
) else (
    echo - Risk Service not running
)

REM Stop Model Service
echo Stopping Model Service...
taskkill /FI "WINDOWTITLE eq Model Service*" /F >NUL 2>&1
if %ERRORLEVEL% EQU 0 (
    echo - Model Service stopped
) else (
    echo - Model Service not running
)

REM Stop Feature Service
echo Stopping Feature Service...
taskkill /FI "WINDOWTITLE eq Feature Service*" /F >NUL 2>&1
if %ERRORLEVEL% EQU 0 (
    echo - Feature Service stopped
) else (
    echo - Feature Service not running
)

REM Stop Market Data Service
echo Stopping Market Data Service...
taskkill /FI "WINDOWTITLE eq Market Data Service*" /F >NUL 2>&1
if %ERRORLEVEL% EQU 0 (
    echo - Market Data Service stopped
) else (
    echo - Market Data Service not running
)

REM Stop Message Bus
echo Stopping Message Bus...
taskkill /FI "WINDOWTITLE eq Message Bus*" /F >NUL 2>&1
if %ERRORLEVEL% EQU 0 (
    echo - Message Bus stopped
) else (
    echo - Message Bus not running
)

REM Stop Service Registry (last)
echo Stopping Service Registry...
taskkill /FI "WINDOWTITLE eq Service Registry*" /F >NUL 2>&1
if %ERRORLEVEL% EQU 0 (
    echo - Service Registry stopped
) else (
    echo - Service Registry not running
)

echo.
echo ========================================================
echo    TRADING SYSTEM STOPPED
echo ========================================================
echo.

echo Press any key to exit...
pause > nul
