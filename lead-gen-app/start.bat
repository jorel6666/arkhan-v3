@echo off
echo ============================================
echo   ARKHAN Lead Generation System - Starting
echo ============================================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Install from https://www.python.org/downloads/
    pause
    exit /b 1
)

REM Check Node.js
node --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js not found. Install from https://nodejs.org/
    pause
    exit /b 1
)

REM Install backend dependencies
echo [1/4] Installing backend dependencies...
cd backend
pip install -r requirements.txt --quiet
if errorlevel 1 (
    echo [ERROR] Failed to install backend dependencies
    pause
    exit /b 1
)

REM Install frontend dependencies
echo [2/4] Installing frontend dependencies...
cd ..\frontend
call npm install --silent
if errorlevel 1 (
    echo [ERROR] Failed to install frontend dependencies
    pause
    exit /b 1
)

REM Start backend
echo [3/4] Starting backend on port 5000...
cd ..\backend
start "ARKHAN Backend" cmd /k python app.py

REM Start frontend
echo [4/4] Starting frontend on port 3000...
cd ..\frontend
start "ARKHAN Frontend" cmd /k npm run dev

echo.
echo ============================================
echo   ARKHAN Lead Gen is running!
echo   Backend:  http://localhost:5000
echo   Frontend: http://localhost:3000
echo ============================================
echo.
echo Press any key to open the dashboard...
pause >nul
start http://localhost:3000
