@echo off
title Clio - Development
cd /d "%~dp0frontend"
echo Starting Clio in development mode...
echo The Tauri layer will start the backend automatically.
call ..\scripts\load_msvc_env.bat
if errorlevel 1 (
    echo.
    echo Development prerequisites are not ready.
    pause & exit /b 1
)
call npm run tauri dev
