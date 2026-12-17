@echo off
setlocal EnableExtensions
chcp 65001 >nul 2>&1
cd /d "%~dp0"

set "PY=%~dp0.venv\Scripts\python.exe"
set "MAIN=%~dp0scripts\main.py"

if not exist "%PY%" (
    echo [ERROR] Python venv not found.
    echo.
    echo Fix: double-click setup.bat ^(it will create .venv and install deps^).
    echo      You also need to run setup.bat after renaming this folder.
    echo.
    pause
    exit /b 1
)

if not exist "%MAIN%" (
    echo [ERROR] scripts\main.py not found:
    echo         %MAIN%
    echo.
    pause
    exit /b 1
)

"%PY%" "%MAIN%" %*
set "CODE=%ERRORLEVEL%"
echo.
if not "%CODE%"=="0" (
    echo [Roman exited with code %CODE%]
)
pause
exit /b %CODE%


