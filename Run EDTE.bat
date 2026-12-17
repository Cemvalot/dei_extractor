@echo off
setlocal
cd /d "%~dp0"

if exist "EDTE.exe" (
    start "" "EDTE.exe"
    exit /b 0
)

if exist "dist\EDTE\EDTE.exe" (
    start "" "dist\EDTE\EDTE.exe"
    exit /b 0
)

if not exist "EDTE.exe" (
    echo EDTE.exe is missing.
    echo Download the ready-to-run Windows package from the latest GitHub Actions run,
    echo or use Build EDTE.bat on a development computer to build it.
    pause
    exit /b 1
)
