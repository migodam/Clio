@echo off
title Clio - Developer Bootstrap
cd /d "%~dp0"
echo === Clio Developer Bootstrap ===
echo.

echo This script prepares the development environment.
echo End users should use the packaged installer instead of setup.bat.
echo.

echo [1/6] Checking for MSVC build tools...
where cl.exe >nul 2>&1
if not errorlevel 1 goto check_rust
if exist "%ProgramFiles(x86)%\Microsoft Visual Studio\2022\BuildTools\VC\Tools\MSVC" goto check_rust
if exist "%ProgramFiles%\Microsoft Visual Studio\2022\BuildTools\VC\Tools\MSVC" goto check_rust

echo        Installing Visual Studio 2022 Build Tools (Desktop development with C++)...
winget install -e --id Microsoft.VisualStudio.2022.BuildTools ^
  --override "--quiet --wait --add Microsoft.VisualStudio.Workload.VCTools --includeRecommended"
if errorlevel 1 (
    echo ERROR: Could not install MSVC Build Tools automatically.
    echo        Install them manually and re-run setup.bat.
    pause & exit /b 1
)

:check_rust
echo [2/6] Checking for Rust...
where rustup >nul 2>&1
if errorlevel 1 (
    echo        Installing Rust via rustup...
    curl -o rustup-init.exe https://win.rustup.rs/x86_64
    rustup-init.exe -y
    del rustup-init.exe
    set "PATH=%USERPROFILE%\.cargo\bin;%PATH%"
) else (
    echo        Rust already installed.
)

echo [3/6] Creating/updating Python virtual environment...
if not exist venv (
    python -m venv venv
    if errorlevel 1 (
        echo ERROR: Python 3.11+ not found.
        pause & exit /b 1
    )
)
venv\Scripts\pip install -r backend\requirements.txt -q
venv\Scripts\pip install pyinstaller -q

echo [4/6] Installing frontend dependencies...
cd frontend
call npm install --silent
if errorlevel 1 (
    cd ..
    echo ERROR: npm install failed. Install Node.js 18+ first.
    pause & exit /b 1
)
cd ..

echo [5/6] Initializing .env...
if not exist .env (
    copy /Y .env.example .env >nul
    echo        Created .env from .env.example
) else (
    echo        Existing .env found. Keeping current file.
)

echo [6/6] Initializing database...
cd backend
..\venv\Scripts\python storage\init_db.py
cd ..

echo.
echo =====================================================
echo  Bootstrap complete.
echo  - Development: double-click start.bat
echo  - Packaging:   double-click build.bat
echo =====================================================
pause
