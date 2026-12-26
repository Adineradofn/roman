@echo off
setlocal EnableExtensions
chcp 65001 >nul 2>&1
cd /d "%~dp0"
set "AUTO="
set "KEEP="
set "MISSING="
set "STARTED="
if /i "%~1"=="/auto" set "AUTO=1"

rem setup-unfinished stays locked while setup runs, and stays behind when something is missing.
call :setup 9>"setup-unfinished"
set "CODE=%ERRORLEVEL%"
if not defined STARTED (
    echo [ERROR] Setup is already running, or this folder cannot be changed.
    call :wait
    exit /b 3
)
if "%CODE%"=="0" del /q "setup-unfinished" >nul 2>&1
exit /b %CODE%

:setup
set "STARTED=1"

echo === Roman setup ===
echo Folder: "%~dp0"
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
set "TRY=0"
:try_packages
set /a TRY+=1
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto :retry_packages
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if not errorlevel 1 goto :packages_ready
:retry_packages
if %TRY% geq 3 goto :fail
echo The download failed. Trying again...
ping -n 6 127.0.0.1 >nul
goto :try_packages

:packages_ready
if not exist "config\config.json" copy /y "config\config.example.json" "config\config.json" >nul

echo.
echo [3/3] Checking ffmpeg and the Visual C++ runtime...
".venv\Scripts\python.exe" "scripts\runtime.py" speech
if not errorlevel 1 goto :check_ffmpeg
echo Roman needs the Microsoft Visual C++ runtime to transcribe speech.
call :install Microsoft.VCRedist.2015+.x64 speech "Install the Visual C++ runtime now"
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
call :install Gyan.FFmpeg ffmpeg "Install ffmpeg now"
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
echo ffmpeg.exe and ffprobe.exe in this folder: "%~dp0bin"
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
%PYCMD% "scripts\setup_parts.py" same-python >nul 2>&1
if errorlevel 1 exit /b 0
".venv\Scripts\python.exe" -m pip --version >nul 2>&1
if not errorlevel 1 set "KEEP=1"
exit /b 0

:wait
if not defined AUTO pause
exit /b 0

:install
if defined AUTO goto :install_now
choice /c YN /m %3
if errorlevel 2 exit /b 1
:install_now
where winget >nul 2>&1
if errorlevel 1 goto :install_direct
call winget install --id %~1 -e --accept-source-agreements --accept-package-agreements --disable-interactivity
if "%~2"=="speech" ".venv\Scripts\python.exe" "scripts\runtime.py" speech
if not "%~2"=="speech" ".venv\Scripts\python.exe" "scripts\runtime.py"
if not errorlevel 1 exit /b 0
:install_direct
echo Downloading it directly...
".venv\Scripts\python.exe" "scripts\setup_parts.py" %~2
exit /b 0
