@echo off
title Clio - Setup
cd /d "%~dp0"
echo === Clio Setup ===
echo.

:: ── 1. MSVC Build Tools (needed to compile Rust/Tauri) ────────────────────
echo [1/5] Checking for MSVC build tools...
where cl.exe >nul 2>&1
if not errorlevel 1 (
    echo        Already installed.
    goto check_rust
)
:: Check common install paths
if exist "%ProgramFiles(x86)%\Microsoft Visual Studio\2022\BuildTools\VC\Tools\MSVC" goto check_rust
if exist "%ProgramFiles%\Microsoft Visual Studio\2022\BuildTools\VC\Tools\MSVC" goto check_rust

echo        Not found. Installing Visual Studio 2022 Build Tools (C++ tools only)...
echo        This downloads ~4 GB. You can cancel and install manually from:
echo        https://aka.ms/vs/17/release/vs_buildtools.exe
echo.
winget install -e --id Microsoft.VisualStudio.2022.BuildTools ^
  --override "--quiet --wait --add Microsoft.VisualStudio.Workload.VCTools --includeRecommended"
if errorlevel 1 (
    echo.
    echo        winget failed. Please install manually:
    echo        1. Download https://aka.ms/vs/17/release/vs_buildtools.exe
    echo        2. Run it, select "Desktop development with C++"
    echo        3. Re-run this setup.bat
    pause & exit /b 1
)
echo        Installed. You may need to restart this terminal once.

:check_rust
:: ── 2. Rust ────────────────────────────────────────────────────────────────
echo [2/5] Checking for Rust...
where rustup >nul 2>&1
if errorlevel 1 (
    echo        Not found. Installing Rust via rustup...
    curl -o rustup-init.exe https://win.rustup.rs/x86_64
    rustup-init.exe -y
    del rustup-init.exe
    set "PATH=%USERPROFILE%\.cargo\bin;%PATH%"
) else (
    echo        Found. Updating...
    rustup update stable >nul 2>&1
)

:: ── 3. Python venv + dependencies ─────────────────────────────────────────
echo [3/5] Setting up Python environment...
if not exist venv (
    echo        Creating virtual environment...
    python -m venv venv
    if errorlevel 1 (
        echo ERROR: Python 3.11+ not found. Install from python.org first.
        pause & exit /b 1
    )
)
echo        Installing Python dependencies...
venv\Scripts\pip install -r backend\requirements.txt -q
venv\Scripts\pip install pyinstaller -q
echo        Done.

:: ── 4. Node / npm dependencies ────────────────────────────────────────────
echo [4/5] Installing frontend dependencies...
cd frontend
call npm install --silent
if errorlevel 1 (
    echo ERROR: npm install failed. Install Node.js 18+ from nodejs.org first.
    pause & exit /b 1
)
cd ..
echo        Done.

:: ── 5. Init database ───────────────────────────────────────────────────────
echo [5/5] Initializing database...
cd backend
..\venv\Scripts\python storage\init_db.py
cd ..
echo        Done.

echo.
echo =====================================================
echo  Setup complete!
echo  - For development:  double-click  start.bat
echo  - For production:   double-click  build.bat
echo =====================================================
pause
