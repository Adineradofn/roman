@echo off
setlocal EnableExtensions
chcp 65001 >nul 2>&1

rem Run from project root (this script lives in scripts\).
set "ROOT=%~dp0.."
cd /d "%ROOT%\"
set "PYW=%ROOT%\.venv\Scripts\pythonw.exe"
set "PY=%ROOT%\.venv\Scripts\python.exe"
set "GUI=%ROOT%\scripts\gui_web.py"

if not exist "%GUI%" (
    echo [ERROR] GUI script not found: "%GUI%"
    pause
    exit /b 1
)

if exist "%PYW%" (
    start "" "%PYW%" "%GUI%"
    exit /b 0
)
if exist "%PY%" (
    start "" "%PY%" "%GUI%"
    exit /b 0
)

echo [ERROR] Python venv not found. Run setup.bat first.
pause
exit /b 1
