@echo off
title Empire of Nations - Starting...

echo ========================================
echo    Empire of Nations - Start Servers
echo ========================================
echo.

:: Start backend (FastAPI) on port 8001
echo [1/2] Starting FastAPI backend on http://localhost:8001 ...
start "FastAPI Backend" cmd /k "cd /d %~dp0backend && venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8001"

:: Wait a moment for backend to initialize
timeout /t 3 /nobreak >nul

:: Start frontend (React + Vite) on port 5174
echo [2/2] Starting React frontend on http://localhost:5174 ...
start "React Frontend" cmd /k "cd /d %~dp0frontend && npm run dev -- --port 5174"

echo.
echo ========================================
echo  Both servers started!
echo    Backend:  http://localhost:8001
echo    Frontend: http://localhost:5174
echo ========================================
echo.
echo Close this window or press any key to keep servers running.
pause >nul
