@echo off
title CampusAssist AI - Demo Launcher
setlocal enabledelayedexpansion

echo ========================================================
echo   CampusAssist AI - Smart Campus Helpdesk (Demo Mode)
echo   The Unforeseen ^| Chubb AI Case Competition, IIT Hyderabad
echo ========================================================
echo.

cd /d "%~dp0"

if not exist "backend\.venv\Scripts\python.exe" (
    echo [ERROR] Python virtual environment not found at backend\.venv
    echo Run: cd backend ^&^& python -m venv .venv ^&^& .venv\Scripts\pip install -r requirements.txt
    pause
    exit /b 1
)

if not exist "frontend\node_modules" (
    echo [ERROR] Frontend dependencies missing at frontend\node_modules
    echo Run: cd frontend ^&^& npm install
    pause
    exit /b 1
)

if not exist "backend\.env" (
    echo [WARN] backend\.env not found. Copying .env.example (offline fallback mode will be used).
    copy ".env.example" "backend\.env" >nul
)

echo [1/3] Checking database and synthetic demo data...
cd backend
.venv\Scripts\python.exe -c "from app.database.session import init_db; from app.seed import seed_if_empty; init_db(); seed_if_empty(); print('Database ready.')"
if errorlevel 1 (
    echo [ERROR] Database initialization failed.
    pause
    exit /b 1
)
cd ..

echo [2/3] Starting FastAPI backend on http://127.0.0.1:8000 ...
start "CampusAssist Backend (8000)" cmd /k "cd /d ""%~dp0backend"" && .venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000"

timeout /t 3 /nobreak >nul

echo [3/3] Starting Vite frontend on http://127.0.0.1:5173 ...
start "CampusAssist Frontend (5173)" cmd /k "cd /d ""%~dp0frontend"" && npm run dev -- --host 127.0.0.1 --port 5173"

echo.
echo ========================================================
echo   CampusAssist AI is starting!
echo   Web App:    http://127.0.0.1:5173/
echo   API Docs:   http://127.0.0.1:8000/docs
echo   Health:     http://127.0.0.1:8000/health
echo.
echo   Demo Logins (also one-click autofill on Login page):
echo     Student: student@campusassist.edu / Student@123
echo     Staff:   academics@campusassist.edu / Staff@123
echo     Admin:   admin@campusassist.edu / Admin@123
echo ========================================================
echo.
pause
