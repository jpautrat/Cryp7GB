@echo off
echo ========================================================
echo    FIXING IMPORT PATHS IN PYTHON FILES
echo ========================================================
echo.
echo This script will fix import paths in all Python files.
echo It will replace 'from infrastructure' with 'from src.infrastructure'.
echo.
echo Press any key to continue or Ctrl+C to cancel...
pause > nul

python fix_import_paths.py

echo.
echo Import paths fixed. Now you can run the system with:
echo start_trading_system_complete.bat
echo.
pause
