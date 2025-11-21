@echo off
echo ========================================================
echo    FIXING IMPORT PATHS IN PYTHON FILES (IMPROVED)
echo ========================================================
echo.
echo This script will fix import paths in key Python files.
echo It will replace 'from infrastructure' with 'from src.infrastructure'.
echo This improved version handles encoding errors and focuses on key directories.
echo.
echo Press any key to continue or Ctrl+C to cancel...
pause > nul

python fix_import_paths_improved.py

echo.
echo Import paths fixed. Now you can run the system with:
echo start_trading_system_fixed_imports.bat
echo.
pause
