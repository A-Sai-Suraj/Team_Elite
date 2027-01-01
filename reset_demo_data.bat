@echo off
title CampusAssist AI - Reset Synthetic Demo Data
echo ========================================================
echo   RESET SYNTHETIC DEMO DATABASE
echo   This will delete backend\campusassist.db and re-seed
echo   fresh synthetic demo PDFs, users, and tickets.
echo   Your .env file and source code will NOT be modified.
echo ========================================================
echo.
set /p CONFIRM="Type RESET to confirm: "
if /I not "%CONFIRM%"=="RESET" (
    echo Cancelled.
    pause
    exit /b 0
)

cd /d "%~dp0backend"
if exist "campusassist.db" del /f /q "campusassist.db"
echo Re-seeding fresh synthetic demo database...
.venv\Scripts\python.exe -m app.seed
echo.
echo Demo database reset complete! You can now run start_demo.bat.
pause
