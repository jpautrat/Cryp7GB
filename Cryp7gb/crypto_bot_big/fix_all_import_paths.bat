@echo off
echo ========================================================
echo    FIXING ALL IMPORT PATHS IN PYTHON FILES
echo ========================================================
echo.
echo This script will fix all types of import paths in Python files:
echo 1. 'from infrastructure' -> 'from src.infrastructure'
echo 2. 'from services' -> 'from src.services'
echo 3. 'import infrastructure' -> 'import src.infrastructure'
echo 4. 'import services' -> 'import src.services'
echo.
echo Press any key to continue or Ctrl+C to cancel...
pause > nul

python fix_all_import_paths.py

echo.
echo All import paths fixed. Now you can run the system with:
echo start_trading_system_fixed_imports.bat
echo.
pause
