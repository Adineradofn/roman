@echo off
setlocal EnableExtensions
chcp 65001 >nul 2>&1
cd /d "%~dp0"
set "AUTO="
set "KEEP="
if /i "%~1"=="/auto" set "AUTO=1"

echo === Roman setup ===
echo Folder: %~dp0
echo.

set "PYCMD="
if exist "python\python.exe" set "PYCMD=python\python.exe"
for %%P in ("py -3.13" "py -3.14" "py -3.12" "python") do call :try_python %%P
if not defined PYCMD (
    echo [ERROR] Python 3.12, 3.13 or 3.14 was not found.
    echo Install Python 3.13 from https://www.python.org/downloads/
    echo and tick "Add python.exe to PATH", then run setup.bat again.
    echo.
    call :wait
    exit /b 1
)
echo [1/3] Using %PYCMD%

if not exist ".venv" goto :create_venv
if defined AUTO call :keep_venv
if defined KEEP goto :install_packages
echo Removing old .venv (safe to rebuild)...
rmdir /s /q ".venv"
if not exist ".venv" goto :create_venv
echo [ERROR] Could not remove .venv. Close Roman and any terminals using it, then try again.
echo.
call :wait
exit /b 1

:create_venv
echo Creating .venv...
%PYCMD% -m venv .venv
if errorlevel 1 (
    echo [ERROR] Failed to create .venv.
    call :wait
    exit /b 1
)

:install_packages
echo.
echo [2/3] Installing dependencies (this can take a few minutes)...
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto :fail
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto :fail
if not exist "config\config.json" copy /y "config\config.example.json" "config\config.json" >nul

echo.
echo [3/3] Checking ffmpeg and the Visual C++ runtime...
".venv\Scripts\python.exe" "scripts\runtime.py" speech
if not errorlevel 1 goto :check_ffmpeg
echo Roman needs the Microsoft Visual C++ runtime to transcribe speech.
call :install Microsoft.VCRedist.2015+.x64 "Install the Visual C++ runtime now with winget"
".venv\Scripts\python.exe" "scripts\runtime.py" speech
if not errorlevel 1 goto :check_ffmpeg
set "MISSING=1"
echo.
echo [WARNING] The Visual C++ runtime is still missing. Install it from:
echo https://aka.ms/vs/17/release/vc_redist.x64.exe
echo.

:check_ffmpeg
".venv\Scripts\python.exe" "scripts\runtime.py"
if not errorlevel 1 goto :done
echo Roman needs ffmpeg to cut and render videos.
call :install Gyan.FFmpeg "Install ffmpeg now with winget"
".venv\Scripts\python.exe" "scripts\runtime.py"
if errorlevel 1 goto :no_ffmpeg

:done
if defined MISSING goto :partial
echo.
echo [OK] Setup complete. Open Roman with roman.vbs.
echo      The first Process run also downloads the speech model (about 500 MB).
echo      After moving or renaming this folder, run setup.bat again.
echo.
call :wait
exit /b 0

:no_ffmpeg
echo.
echo [WARNING] Everything else is installed, but ffmpeg is still missing.
echo Install it with:  winget install Gyan.FFmpeg
echo or download it from https://www.gyan.dev/ffmpeg/builds/ and put
echo ffmpeg.exe and ffprobe.exe in this folder: %~dp0bin
echo Then open Roman with roman.vbs.

:partial
echo.
echo [WARNING] Setup finished, but something above still needs to be installed.
echo.
call :wait
exit /b 2

:fail
echo.
echo [ERROR] Dependency install failed. Check your internet connection and try again.
call :wait
exit /b 1

:try_python
if defined PYCMD exit /b 0
%~1 -c "import sys; sys.exit(0 if (3, 12) <= sys.version_info[:2] <= (3, 14) else 1)" >nul 2>&1
if not errorlevel 1 set "PYCMD=%~1"
exit /b 0

:keep_venv
%PYCMD% -c "import pathlib, sys; sys.exit('version = ' + sys.version.split()[0] not in pathlib.Path('.venv/pyvenv.cfg').read_text())" >nul 2>&1
if errorlevel 1 exit /b 0
".venv\Scripts\python.exe" -m pip --version >nul 2>&1
if not errorlevel 1 set "KEEP=1"
exit /b 0

:wait
if not defined AUTO pause
exit /b 0

:install
where winget >nul 2>&1
if errorlevel 1 exit /b 1
if defined AUTO goto :install_now
choice /c YN /m %2
if errorlevel 2 exit /b 1
:install_now
call winget install --id %~1 -e --accept-source-agreements --accept-package-agreements --disable-interactivity
exit /b 0
