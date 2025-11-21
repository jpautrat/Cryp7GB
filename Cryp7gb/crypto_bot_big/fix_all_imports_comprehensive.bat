@echo off
echo ========================================================
echo    COMPREHENSIVE IMPORT PATH FIXER
echo ========================================================
echo.
echo This script will fix all types of import paths in Python files.
echo It handles:
echo 1. 'from infrastructure' -^> 'from src.infrastructure'
echo 2. 'from services' -^> 'from src.services'
echo 3. 'import infrastructure' -^> 'import src.infrastructure'
echo 4. 'import services' -^> 'import src.services'
echo 5. 'from core' -^> 'from src.core'
echo 6. 'import core' -^> 'import src.core'
echo 7. 'from data' -^> 'from src.data'
echo 8. 'import data' -^> 'import src.data'
echo 9. 'from validation' -^> 'from src.validation'
echo 10. 'import validation' -^> 'import src.validation'
echo.
echo Press any key to continue or Ctrl+C to cancel...
pause > nul

python fix_all_import_paths_comprehensive.py

echo.
echo Import paths fixed. Now you can run the system with:
echo start_trading_system_comprehensive.bat
echo.
pause
