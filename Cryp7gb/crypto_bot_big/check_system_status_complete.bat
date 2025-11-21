@echo off
echo ========================================================
echo    LIVE TRADING SYSTEM STATUS CHECK
echo ========================================================
echo.

REM Check if services are running
echo Checking if trading system services are running...
echo.

set SERVICES_RUNNING=0
set SERVICES_TOTAL=0

REM Check Service Registry
set /a SERVICES_TOTAL+=1
tasklist /FI "WINDOWTITLE eq Service Registry*" 2>NUL | find /i "cmd.exe" >NUL
if %ERRORLEVEL% EQU 0 (
    echo [RUNNING] Service Registry
    set /a SERVICES_RUNNING+=1
) else (
    echo [STOPPED] Service Registry
)

REM Check Message Bus
set /a SERVICES_TOTAL+=1
tasklist /FI "WINDOWTITLE eq Message Bus*" 2>NUL | find /i "cmd.exe" >NUL
if %ERRORLEVEL% EQU 0 (
    echo [RUNNING] Message Bus
    set /a SERVICES_RUNNING+=1
) else (
    echo [STOPPED] Message Bus
)

REM Check Market Data Service
set /a SERVICES_TOTAL+=1
tasklist /FI "WINDOWTITLE eq Market Data Service*" 2>NUL | find /i "cmd.exe" >NUL
if %ERRORLEVEL% EQU 0 (
    echo [RUNNING] Market Data Service
    set /a SERVICES_RUNNING+=1
) else (
    echo [STOPPED] Market Data Service
)

REM Check Feature Service
set /a SERVICES_TOTAL+=1
tasklist /FI "WINDOWTITLE eq Feature Service*" 2>NUL | find /i "cmd.exe" >NUL
if %ERRORLEVEL% EQU 0 (
    echo [RUNNING] Feature Service
    set /a SERVICES_RUNNING+=1
) else (
    echo [STOPPED] Feature Service
)

REM Check Model Service
set /a SERVICES_TOTAL+=1
tasklist /FI "WINDOWTITLE eq Model Service*" 2>NUL | find /i "cmd.exe" >NUL
if %ERRORLEVEL% EQU 0 (
    echo [RUNNING] Model Service
    set /a SERVICES_RUNNING+=1
) else (
    echo [STOPPED] Model Service
)

REM Check Risk Service
set /a SERVICES_TOTAL+=1
tasklist /FI "WINDOWTITLE eq Risk Service*" 2>NUL | find /i "cmd.exe" >NUL
if %ERRORLEVEL% EQU 0 (
    echo [RUNNING] Risk Service
    set /a SERVICES_RUNNING+=1
) else (
    echo [STOPPED] Risk Service
)

REM Check Portfolio Service
set /a SERVICES_TOTAL+=1
tasklist /FI "WINDOWTITLE eq Portfolio Service*" 2>NUL | find /i "cmd.exe" >NUL
if %ERRORLEVEL% EQU 0 (
    echo [RUNNING] Portfolio Service
    set /a SERVICES_RUNNING+=1
) else (
    echo [STOPPED] Portfolio Service
)

REM Check Strategy Service
set /a SERVICES_TOTAL+=1
tasklist /FI "WINDOWTITLE eq Strategy Service*" 2>NUL | find /i "cmd.exe" >NUL
if %ERRORLEVEL% EQU 0 (
    echo [RUNNING] Strategy Service
    set /a SERVICES_RUNNING+=1
) else (
    echo [STOPPED] Strategy Service
)

REM Check Execution Service
set /a SERVICES_TOTAL+=1
tasklist /FI "WINDOWTITLE eq Execution Service*" 2>NUL | find /i "cmd.exe" >NUL
if %ERRORLEVEL% EQU 0 (
    echo [RUNNING] Execution Service
    set /a SERVICES_RUNNING+=1
) else (
    echo [STOPPED] Execution Service
)

REM Check API Gateway
set /a SERVICES_TOTAL+=1
tasklist /FI "WINDOWTITLE eq API Gateway*" 2>NUL | find /i "cmd.exe" >NUL
if %ERRORLEVEL% EQU 0 (
    echo [RUNNING] API Gateway
    set /a SERVICES_RUNNING+=1
) else (
    echo [STOPPED] API Gateway
)

REM Check Web Service
set /a SERVICES_TOTAL+=1
tasklist /FI "WINDOWTITLE eq Web Service*" 2>NUL | find /i "cmd.exe" >NUL
if %ERRORLEVEL% EQU 0 (
    echo [RUNNING] Web Service
    set /a SERVICES_RUNNING+=1
) else (
    echo [STOPPED] Web Service
)

REM Check System Monitor
set /a SERVICES_TOTAL+=1
tasklist /FI "WINDOWTITLE eq System Monitor*" 2>NUL | find /i "cmd.exe" >NUL
if %ERRORLEVEL% EQU 0 (
    echo [RUNNING] System Monitor
    set /a SERVICES_RUNNING+=1
) else (
    echo [STOPPED] System Monitor
)

REM Check System Controller
set /a SERVICES_TOTAL+=1
tasklist /FI "WINDOWTITLE eq System Controller*" 2>NUL | find /i "cmd.exe" >NUL
if %ERRORLEVEL% EQU 0 (
    echo [RUNNING] System Controller
    set /a SERVICES_RUNNING+=1
) else (
    echo [STOPPED] System Controller
)

echo.
echo ========================================================
echo    SYSTEM STATUS SUMMARY
echo ========================================================
echo.
echo Services running: %SERVICES_RUNNING% of %SERVICES_TOTAL%

if %SERVICES_RUNNING% EQU %SERVICES_TOTAL% (
    echo.
    echo [OK] All services are running.
    echo.
    echo Web interface: http://localhost:8509
    echo API Gateway: http://localhost:8508
) else (
    echo.
    echo [WARNING] Some services are not running.
    echo.
    echo To start the trading system, run:
    echo start_trading_system_complete.bat
)

echo.
echo Press any key to exit...
pause > nul
