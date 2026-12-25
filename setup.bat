@echo off
setlocal EnableExtensions
chcp 65001 >nul 2>&1
cd /d "%~dp0"

echo === Roman setup ===
echo Folder: %~dp0
echo.

set "PYCMD="
for %%P in ("py -3.13" "py -3.14" "py -3.12" "python") do call :try_python %%P
if not defined PYCMD (
    echo [ERROR] Python 3.12, 3.13 or 3.14 was not found.
    echo Install Python 3.13 from https://www.python.org/downloads/
    echo and tick "Add python.exe to PATH", then run setup.bat again.
    echo.
    pause
    exit /b 1
)
echo [1/3] Using %PYCMD%

if not exist ".venv" goto :create_venv
echo Removing old .venv (safe to rebuild)...
rmdir /s /q ".venv"
if not exist ".venv" goto :create_venv
echo [ERROR] Could not remove .venv. Close Roman and any terminals using it, then try again.
echo.
pause
exit /b 1

:create_venv
echo Creating .venv...
%PYCMD% -m venv .venv
if errorlevel 1 (
    echo [ERROR] Failed to create .venv.
    pause
    exit /b 1
)

echo.
echo [2/3] Installing dependencies (this can take a few minutes)...
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto :fail
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto :fail
if not exist "config\config.json" copy /y "config\config.example.json" "config\config.json" >nul

echo.
echo [3/3] Checking ffmpeg...
".venv\Scripts\python.exe" "scripts\runtime.py"
if not errorlevel 1 goto :done
echo Roman needs ffmpeg to cut and render videos.
where winget >nul 2>&1
if errorlevel 1 goto :no_ffmpeg
choice /c YN /m "Install ffmpeg now with winget"
if errorlevel 2 goto :no_ffmpeg
call winget install --id Gyan.FFmpeg -e --accept-source-agreements --accept-package-agreements
".venv\Scripts\python.exe" "scripts\runtime.py"
if errorlevel 1 goto :no_ffmpeg

:done
echo.
echo [OK] Setup complete. Open Roman with roman.vbs.
echo      The first Process run also downloads the speech model (about 500 MB).
echo      After moving or renaming this folder, run setup.bat again.
echo.
pause
exit /b 0

:no_ffmpeg
echo.
echo [WARNING] Everything else is installed, but ffmpeg is still missing.
echo Install it with:  winget install Gyan.FFmpeg
echo or download it from https://www.gyan.dev/ffmpeg/builds/ and put
echo ffmpeg.exe and ffprobe.exe in this folder: %~dp0bin
echo Then open Roman with roman.vbs.
echo.
pause
exit /b 1

:fail
echo.
echo [ERROR] Dependency install failed. Check your internet connection and try again.
pause
exit /b 1

:try_python
if defined PYCMD exit /b 0
%~1 -c "import sys; sys.exit(0 if (3, 12) <= sys.version_info[:2] <= (3, 14) else 1)" >nul 2>&1
if not errorlevel 1 set "PYCMD=%~1"
exit /b 0
