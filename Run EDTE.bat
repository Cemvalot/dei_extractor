@echo off
setlocal
cd /d "%~dp0"

if not exist "dist\EDTE\EDTE.exe" (
    echo First run: building EDTE for Windows...
    call "Build EDTE.bat"
    if errorlevel 1 (
        echo EDTE build failed. Check the error above.
        pause
        exit /b 1
    )
)

start "" "dist\EDTE\EDTE.exe"
