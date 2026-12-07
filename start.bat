@echo off
title Video Downloader - Start

REM Prefer Python 3.14+ (installed via Microsoft Store), fallback to PATH python
set PY_CMD=python
for /f "delims=" %%i in ('py -3.14 -c "import sys; print(sys.executable)" 2^>nul') do set PY_CMD=%%i
echo [env] using python: %PY_CMD%

where npm >nul 2>&1
if errorlevel 1 (
    echo [ERROR] npm not found. Install Node.js first.
    pause
    exit /b 1
)

REM kill old processes on ports
for %%p in (8000 5173) do (
    for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":%%p " ^| findstr "LISTENING" 2^>nul') do (
        echo [kill] port %%p pid=%%a
        taskkill /PID %%a /F >nul 2>&1
    )
)
timeout /t 2 /nobreak >nul

echo [start] backend (FastAPI :8000) ...
start "Backend-8000" cmd /k "cd /d %~dp0backend && %PY_CMD% -m uvicorn main:app --host 0.0.0.0 --port 8000"

timeout /t 4 /nobreak >nul

echo [start] frontend (Vite :5173) ...
start "Frontend-5173" cmd /k "cd /d %~dp0frontend && npm run dev"

echo.
echo ========================================
echo   DONE! Open http://localhost:5173
echo   Close THIS window won't stop services
echo   To stop: double-click stop.bat
echo ========================================
echo.
pause
