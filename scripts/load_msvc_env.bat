@echo off

where link.exe >nul 2>&1
if not errorlevel 1 (
    exit /b 0
)

set "VS_DEV_CMD="

for %%P in (
    "%ProgramFiles(x86)%\Microsoft Visual Studio\2022\BuildTools\Common7\Tools\VsDevCmd.bat"
    "%ProgramFiles(x86)%\Microsoft Visual Studio\2022\Community\Common7\Tools\VsDevCmd.bat"
    "%ProgramFiles(x86)%\Microsoft Visual Studio\2022\Professional\Common7\Tools\VsDevCmd.bat"
    "%ProgramFiles(x86)%\Microsoft Visual Studio\2022\Enterprise\Common7\Tools\VsDevCmd.bat"
    "%ProgramFiles%\Microsoft Visual Studio\2022\BuildTools\Common7\Tools\VsDevCmd.bat"
    "%ProgramFiles%\Microsoft Visual Studio\2022\Community\Common7\Tools\VsDevCmd.bat"
    "%ProgramFiles%\Microsoft Visual Studio\2022\Professional\Common7\Tools\VsDevCmd.bat"
    "%ProgramFiles%\Microsoft Visual Studio\2022\Enterprise\Common7\Tools\VsDevCmd.bat"
    "%ProgramFiles(x86)%\Microsoft Visual Studio\2019\BuildTools\Common7\Tools\VsDevCmd.bat"
    "%ProgramFiles(x86)%\Microsoft Visual Studio\2019\Community\Common7\Tools\VsDevCmd.bat"
    "%ProgramFiles(x86)%\Microsoft Visual Studio\2019\Professional\Common7\Tools\VsDevCmd.bat"
    "%ProgramFiles(x86)%\Microsoft Visual Studio\2019\Enterprise\Common7\Tools\VsDevCmd.bat"
) do (
    if exist %%~P (
        set "VS_DEV_CMD=%%~P"
        goto found_vsdevcmd
    )
)

if defined VSINSTALLDIR (
    if exist "%VSINSTALLDIR%Common7\Tools\VsDevCmd.bat" (
        set "VS_DEV_CMD=%VSINSTALLDIR%Common7\Tools\VsDevCmd.bat"
        goto found_vsdevcmd
    )
)

echo ERROR: Visual Studio C++ Build Tools were not found.
echo        Run setup.bat first, or install "Desktop development with C++".
exit /b 1

:found_vsdevcmd
call "%VS_DEV_CMD%" >nul 2>&1
if errorlevel 1 (
    echo ERROR: Failed to load Visual Studio build environment.
    exit /b 1
)

where link.exe >nul 2>&1
if errorlevel 1 (
    echo ERROR: link.exe is still unavailable after loading VsDevCmd.
    echo        Check that the C++ toolchain was installed correctly.
    exit /b 1
)

exit /b 0
