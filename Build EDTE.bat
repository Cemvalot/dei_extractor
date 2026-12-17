@echo off
setlocal
cd /d "%~dp0"

where py >nul 2>nul || (echo Python 3.11 and the Python launcher are required. & exit /b 1)
py -3.11 --version >nul 2>nul || (echo Python 3.11 is required. & exit /b 1)
where npm >nul 2>nul || (echo Node.js and npm are required. & exit /b 1)

if not exist ".venv\Scripts\python.exe" py -3.11 -m venv .venv || exit /b 1
".venv\Scripts\python.exe" -m pip install -r requirements.txt -r webapp\requirements.txt -r desktop\requirements.txt . || exit /b 1

pushd frontend
call npm ci || (popd & exit /b 1)
set "DESKTOP_EXPORT=1"
set "NEXT_PUBLIC_API_BASE_URL=/api"
call npm run build || (popd & exit /b 1)
popd

".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --windowed --name EDTE --add-data "frontend\out;frontend\out" --collect-all webview --collect-all pythonnet --hidden-import clr --collect-submodules uvicorn --collect-submodules webapp --collect-submodules dei_extractor desktop\launcher.py || exit /b 1

echo.
echo Built dist\EDTE\EDTE.exe
exit /b 0
