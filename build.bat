@echo off
title Clio - Production Build
cd /d "%~dp0"
echo === Clio Production Build ===
echo.
echo This script builds the backend sidecar and the Windows installer.
echo.
call scripts\load_msvc_env.bat
if errorlevel 1 (
    echo.
    echo Build prerequisites are not ready.
    pause & exit /b 1
)
venv\Scripts\python scripts\build.py
if errorlevel 1 (
    echo.
    echo Build failed.
    pause & exit /b 1
)
echo.
echo Build complete.
pause
