@echo off
title Clio - Setup
cd /d "%~dp0"
echo === Clio Setup ===
echo.

if not exist venv (
    echo Creating Python virtual environment...
    python -m venv venv
    if errorlevel 1 (
        echo ERROR: Python not found. Install Python 3.11+ first.
        pause & exit /b 1
    )
)

echo Installing Python dependencies...
venv\Scripts\pip install -r backend\requirements.txt
if errorlevel 1 (
    echo ERROR: pip install failed.
    pause & exit /b 1
)

echo.
echo Installing frontend dependencies...
cd frontend
call npm install
if errorlevel 1 (
    echo ERROR: npm install failed. Install Node.js first.
    pause & exit /b 1
)
cd ..

echo.
echo ==========================================
echo  Setup complete!
echo  Run start.bat to launch Clio.
echo ==========================================
pause
