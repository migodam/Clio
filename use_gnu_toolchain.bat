@echo off
title Switch Rust to GNU toolchain (no Visual Studio needed)
cd /d "%~dp0"
echo =====================================================
echo  This script switches Rust to the GNU toolchain.
echo  Requires: ~180 MB download (TDM-GCC)
echo  No Visual Studio or MSVC needed after this.
echo =====================================================
echo.

:: ── 1. Install TDM-GCC (MinGW GCC for Windows) ────────────────────────────
echo [1/3] Installing TDM-GCC (MinGW C++ compiler)...
winget install -e --id TDM-GCC.TDM-GCC
if errorlevel 1 (
    echo.
    echo        winget failed. Try manually:
    echo        https://jmeubank.github.io/tdm-gcc/download/
    echo        Download and install "tdm64-gcc-*.exe", then re-run this script.
    pause & exit /b 1
)

:: ── 2. Install GNU Rust toolchain ─────────────────────────────────────────
echo.
echo [2/3] Installing Rust GNU toolchain...
rustup toolchain install stable-x86_64-pc-windows-gnu
rustup default stable-x86_64-pc-windows-gnu

:: ── 3. Configure Cargo to use GNU target ──────────────────────────────────
echo.
echo [3/3] Configuring Cargo...
if not exist "frontend\src-tauri\.cargo" mkdir "frontend\src-tauri\.cargo"
(
echo [build]
echo target = "x86_64-pc-windows-gnu"
) > "frontend\src-tauri\.cargo\config.toml"

echo.
echo =====================================================
echo  Done!
echo  1. Close ALL terminal windows
echo  2. Open a NEW PowerShell / cmd window
echo  3. Run:  cd %~dp0frontend ^&^& npm run tauri dev
echo =====================================================
pause
