@echo off
setlocal EnableExtensions
chcp 65001 >nul 2>&1
cd /d "%~dp0"

set "PYW=%~dp0.venv\Scripts\pythonw.exe"
set "PY=%~dp0.venv\Scripts\python.exe"
set "MAIN=%~dp0scripts\main.py"
set "GUI=%~dp0scripts\gui_web.py"
set "PIPELINE=%~dp0scripts\run.bat"
set "GUI_VBS=%~dp0scripts\run_gui_silent.vbs"

rem Usage:
rem   roman.bat           -> GUI (no console, default)
rem   roman.bat gui       -> GUI
rem   roman.bat pipeline  -> run scripts\run.bat (full pipeline, console/log)
rem   roman.bat cli       -> legacy menu (scripts\main.py)

if not exist "%PY%" if not exist "%PYW%" (
    echo [ERROR] Python venv not found.
    echo.
    echo Fix: double-click setup.bat ^(it will create .venv and install deps^).
    echo      You also need to run setup.bat after renaming this folder.
    echo.
    pause
    exit /b 1
)

if /I "%~1"=="gui" goto :gui
if /I "%~1"=="pipeline" goto :pipeline
if /I "%~1"=="run" goto :pipeline
if /I "%~1"=="cli" goto :cli
if "%~1"=="" goto :gui
goto :cli

:gui
if not exist "%GUI%" (
    echo [ERROR] scripts\gui.py not found: "%GUI%"
    echo.
    pause
    exit /b 1
)
where wscript >nul 2>&1
if not errorlevel 1 if exist "%GUI_VBS%" (
    start "" wscript //nologo "%GUI_VBS%"
    exit /b 0
)
if exist "%PYW%" (
    start "" "%PYW%" "%GUI%"
    exit /b 0
)
start "" "%PY%" "%GUI%"
exit /b 0

:pipeline
if not exist "%PIPELINE%" (
    echo [ERROR] scripts\run.bat not found: "%PIPELINE%"
    echo.
    pause
    exit /b 1
)
call "%PIPELINE%" %2 %3 %4 %5 %6 %7 %8 %9
set "CODE=%ERRORLEVEL%"
goto :done

:cli
if not exist "%MAIN%" (
    echo [ERROR] scripts\main.py not found: "%MAIN%"
    echo.
    pause
    exit /b 1
)
"%PY%" "%MAIN%" %*
set "CODE=%ERRORLEVEL%"

:done
echo.
if not "%CODE%"=="0" (
    echo [Roman exited with code %CODE%]
)
pause
exit /b %CODE%
