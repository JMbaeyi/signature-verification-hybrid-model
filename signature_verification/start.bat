@echo off
REM SigVerify - Start Backend and Frontend Servers
REM This script starts both the FastAPI backend and Next.js frontend

echo.
echo ==========================================
echo    SigVerify System Startup
echo ==========================================
echo.

REM Check if running from correct directory
if not exist "backend" (
    echo Error: Please run this script from the signature_verification directory
    echo Expected: signature_verification\start.bat
    pause
    exit /b 1
)

echo Starting SigVerify system...
echo.

REM Start Backend
echo [1/2] Starting FastAPI Backend on http://localhost:8000
start cmd /k "cd backend && python main.py"
timeout /t 3 /nobreak

REM Start Frontend  
echo [2/2] Starting Next.js Frontend on http://localhost:3000
start cmd /k "cd frontend && npm run dev"

echo.
echo ==========================================
echo    Servers Starting...
echo ==========================================
echo.
echo Backend:  http://localhost:8000
echo Frontend: http://localhost:3000
echo.
echo API Docs: http://localhost:8000/docs
echo.
echo Note: It may take a few moments for servers to fully start.
echo Press Ctrl+C in each terminal to stop the servers.
echo.

timeout /t 5 /nobreak
