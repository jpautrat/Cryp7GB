@echo off
echo ========================================================
echo    INSTITUTIONAL-GRADE CRYPTO TRADING BOT
echo ========================================================
echo.
echo This script will:
echo  1. Download pre-trained ML models
echo  2. Launch the enhanced trading bot
echo.
echo IMPORTANT: This bot will execute real trades with real money
echo            and will never make trades larger than 15%% of your portfolio.
echo.
echo Press any key to continue or CTRL+C to cancel...
pause > nul

REM Create necessary directories
if not exist "models" mkdir models
if not exist "logs" mkdir logs

REM Download pre-trained models
echo.
echo ========================================================
echo    STEP 1: DOWNLOADING PRE-TRAINED MODELS
echo ========================================================
echo.
python enhanced_bot.py --download-models

echo.
echo ========================================================
echo    STEP 2: LAUNCHING TRADING BOT
echo ========================================================
echo.
echo Select trading mode:
echo.
echo 1. SIMULATION MODE (no real trades)
echo 2. LIVE TRADING MODE (real trades with real money)
echo.
set /p MODE=Enter your choice (1 or 2): 

if "%MODE%"=="1" (
    echo.
    echo Starting bot in SIMULATION mode...
    echo.
    python enhanced_bot.py --symbol BTC/USD --timeframe 1m --interval 0.05 --max-position 0.15
) else if "%MODE%"=="2" (
    echo.
    echo WARNING: You are about to start LIVE trading with real money.
    echo.
    echo Type 'LIVE' to confirm and start live trading: 
    set /p CONFIRM=
    
    if /i "%CONFIRM%"=="LIVE" (
        echo.
        echo Starting bot in LIVE trading mode...
        echo.
        python enhanced_bot.py --symbol BTC/USD --timeframe 1m --interval 0.05 --max-position 0.15 --live
    ) else (
        echo.
        echo Live trading cancelled.
    )
) else (
    echo.
    echo Invalid choice. Exiting.
)

echo.
echo Bot execution completed.
echo.
echo Press any key to exit...
pause > nul
