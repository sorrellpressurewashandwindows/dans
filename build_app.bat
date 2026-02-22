@echo off
setlocal
cd /d "%~dp0"

echo [1/3] Checking Python...
python --version
if errorlevel 1 (
  echo Python not found. Install Python 3.10+ and try again.
  exit /b 1
)

echo [2/3] Installing/Updating PyInstaller...
python -m pip install --upgrade pip pyinstaller
if errorlevel 1 exit /b 1

echo [3/3] Building cleaner-planner executable...
python -m PyInstaller --noconfirm --clean --name cleaner-planner --onefile --windowed app.py
if errorlevel 1 exit /b 1

echo.
echo Done. Your app is here:
echo   dist\cleaner-planner.exe
endlocal
