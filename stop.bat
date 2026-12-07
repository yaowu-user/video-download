@echo off
title Video Downloader - Stop

for %%p in (8000 8001 5173) do (
    for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":%%p " ^| findstr "LISTENING" 2^>nul') do (
        echo [stop] port %%p pid=%%a
        taskkill /PID %%a /F >nul 2>&1
    )
)

taskkill /F /IM python.exe >nul 2>&1
taskkill /F /IM chrome.exe >nul 2>&1
taskkill /F /IM node.exe >nul 2>&1

echo.
echo Done.
timeout /t 2 /nobreak >nul
