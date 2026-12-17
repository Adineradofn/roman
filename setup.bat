@echo off
setlocal EnableExtensions
chcp 65001 >nul 2>&1
cd /d "%~dp0"

echo === Roman setup ===
echo Folder: %~dp0
echo.

where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python was not found on PATH.
    echo Install Python 3.11+ from https://www.python.org/downloads/ and try again.
    echo.
    pause
    exit /b 1
)

if not exist ".venv" goto :create_venv

echo Removing old .venv (safe to rebuild)...
rmdir /s /q ".venv"
if not exist ".venv" goto :create_venv

echo [ERROR] Could not remove .venv. Close any terminals using it and try again.
echo.
pause
exit /b 1

:create_venv

echo Creating .venv...
python -m venv .venv
if errorlevel 1 (
    echo [ERROR] Failed to create .venv.
    pause
    exit /b 1
)

echo Installing dependencies...
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto :fail
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto :fail

echo.
echo [OK] Setup complete. You can now run roman.bat or scripts\run.bat.
echo     (After renaming this folder, just run setup.bat again.)
echo.
pause
exit /b 0

:fail
echo.
echo [ERROR] Dependency install failed. Check your internet connection and try again.
pause
exit /b 1

