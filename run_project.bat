@echo off
title Project Runner
echo Starting Project...
echo ----------------------------------------
echo [>                   ] 0%
timeout /t 1 >nul
echo [=====>              ] 25%
timeout /t 1 >nul
echo [==========>         ] 50%
timeout /t 1 >nul
echo [===============>    ] 75%
timeout /t 1 >nul
echo [====================] 100%
echo ----------------------------------------
echo Launching main.py...
echo.
python main.py
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
    echo ERROR: The script encountered an error.
    echo Error Code: %ERRORLEVEL%
    echo !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
)
echo.
echo ========================================
echo Execution Finished.
echo You can close this window manually.
echo ========================================
pause
