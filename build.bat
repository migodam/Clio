@echo off
title Clio - Production Build
cd /d "%~dp0"
echo === Clio Production Build ===
echo.

:: ── 1. Build Python backend into a single exe ─────────────────────────────
echo [1/3] Building Python backend (PyInstaller)...
if not exist venv\Scripts\pyinstaller.exe (
    echo        Installing PyInstaller...
    venv\Scripts\pip install pyinstaller -q
)

cd backend
..\venv\Scripts\pyinstaller clio_backend.spec ^
    --distpath ..\frontend\src-tauri\binaries\_tmp ^
    --workpath ..\frontend\src-tauri\binaries\_build ^
    --noconfirm --clean
if errorlevel 1 (
    echo ERROR: PyInstaller build failed.
    cd ..
    pause & exit /b 1
)
cd ..

:: ── 2. Move binary to Tauri sidecar location ──────────────────────────────
echo [2/3] Installing backend sidecar...
if not exist "frontend\src-tauri\binaries" mkdir "frontend\src-tauri\binaries"

:: Remove old binary if present
if exist "frontend\src-tauri\binaries\clio-backend-x86_64-pc-windows-msvc.exe" (
    del /f "frontend\src-tauri\binaries\clio-backend-x86_64-pc-windows-msvc.exe"
)

move "frontend\src-tauri\binaries\_tmp\clio-backend.exe" ^
     "frontend\src-tauri\binaries\clio-backend-x86_64-pc-windows-msvc.exe"
if errorlevel 1 (
    echo ERROR: Could not move clio-backend.exe
    pause & exit /b 1
)

:: Clean PyInstaller temp dirs
rmdir /s /q "frontend\src-tauri\binaries\_tmp"
rmdir /s /q "frontend\src-tauri\binaries\_build"

:: ── 3. Build Tauri installer ───────────────────────────────────────────────
echo [3/3] Building Tauri installer...
cd frontend
call npm run tauri build
if errorlevel 1 (
    echo ERROR: Tauri build failed.
    cd ..
    pause & exit /b 1
)
cd ..

echo.
echo =====================================================
echo  Build complete!
echo  Installer: frontend\src-tauri\target\release\bundle\nsis\
echo =====================================================
pause
