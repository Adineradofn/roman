@echo off
rem ===========================================================================
rem  roman pipeline runner
rem    scripts\fetch.py        -> downloads a new clip into videos\raw\   (no cooldown)
rem    scripts\find_moments.py -> (optional) scan VOD, cut top windows into videos\raw\
rem    scripts\process.py      -> renders videos\raw\ clips into videos\ready\   (subtitles + 9:16)
rem    scripts\upload.py       -> uploads one videos\ready\ clip          (3h cooldown, needs OAuth)
rem
rem  Usage: run.bat [VOD_URL] [extra scripts\find_moments.py flags...]
rem  If no VOD_URL is given, you are prompted; Enter skips to process.
rem
rem  Every step's stdout/stderr, exit code and timestamp is appended to
rem  logs\pipeline.log. Exit codes: 0 = ok, 1 = a step failed or setup broke.
rem ===========================================================================
setlocal EnableExtensions EnableDelayedExpansion
chcp 65001 >nul 2>&1

rem Run from project root (this script lives in scripts\).
set "ROOT=%~dp0.."
cd /d "%ROOT%\"
set "PY=%ROOT%\.venv\Scripts\python.exe"
set "LOGDIR=%ROOT%\logs"
set "LOGFILE=%ROOT%\logs\pipeline.log"
set "STEPLOG=%ROOT%\logs\step.tmp"
set "FAILED=0"

rem Force UTF-8 + unbuffered output so anything printed (even Japanese
rem subtitle text) is written to the log without a UnicodeEncodeError.
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
set "PYTHONUNBUFFERED=1"

rem Keep Hugging Face / faster-whisper model downloads on D: when it exists.
rem Without a D: drive, scripts\runtime.py picks a folder in the user profile.
if exist "D:\" (
    set "HF_HOME=D:\data\whisper"
    set "HUGGINGFACE_HUB_CACHE=D:\data\whisper\hub"
)

rem Make sure the log folder exists before the first write.
if not exist "%LOGDIR%" mkdir "%LOGDIR%" >nul 2>&1
if not exist "%LOGDIR%" (
    echo [run] ERROR: could not create log directory "%LOGDIR%"
    exit /b 1
)

echo.>> "%LOGFILE%"
echo ============================================================>> "%LOGFILE%"
echo [%DATE% %TIME%] START pipeline>> "%LOGFILE%"
echo [run] Log file: "%LOGFILE%"

if not exist "%PY%" (
    echo [%DATE% %TIME%] ERROR python not found at "%PY%">> "%LOGFILE%"
    echo [run] ERROR: Python venv not found.
    echo [run] Fix: double-click setup.bat ^(creates .venv and installs deps^).
    echo [run] Also run setup.bat after renaming this folder.
    exit /b 1
)

rem Optional VOD URL: arg1, or prompt interactively. Extra args after URL are forwarded.
set "VOD_URL=%~1"
set "VOD_EXTRA=%~2 %~3 %~4 %~5 %~6 %~7 %~8 %~9"
if not defined VOD_URL (
    set /p "VOD_URL=Enter VOD URL (or press Enter to skip to process.py): "
)
rem Strip surrounding quotes if entered interactively.
if defined VOD_URL (
    set "VOD_URL=!VOD_URL:"=!"
)

rem ---------------------------------------------------------------------------
rem 1. fetch.py - always runs
rem ---------------------------------------------------------------------------
call :run_step scripts\fetch.py
if not "!CODE!"=="0" (
    echo [run] WARNING: fetch exited with code !CODE!; continuing.
    echo [%DATE% %TIME%] WARNING fetch failed; continuing anyway.>> "%LOGFILE%"
    set "FAILED=1"
)

rem ---------------------------------------------------------------------------
rem 2. find_moments - optional VOD scan/cut into raw\ (before process)
rem ---------------------------------------------------------------------------
if defined VOD_URL (
    echo [run] === find_moments ===
    echo [%DATE% %TIME%] START find_moments>> "%LOGFILE%"
    "%PY%" "%~dp0find_moments.py" "!VOD_URL!" --cut --top 5 --window 25 --min-gap 600 !VOD_EXTRA! > "%STEPLOG%" 2>&1
    set "CODE=!ERRORLEVEL!"
    if exist "%STEPLOG%" (
        type "%STEPLOG%"
        type "%STEPLOG%" >> "%LOGFILE%"
        del /q "%STEPLOG%" >nul 2>&1
    )
    echo [%DATE% %TIME%] find_moments exit=!CODE!>> "%LOGFILE%"
    if not "!CODE!"=="0" (
        echo [run] WARNING: find_moments exited with code !CODE!; continuing.
        echo [%DATE% %TIME%] WARNING find_moments failed; continuing anyway.>> "%LOGFILE%"
        set "FAILED=1"
    )
) else (
    echo [run] SKIP: no VOD URL provided; skipping find_moments.
    echo [%DATE% %TIME%] SKIP find_moments ^(no VOD URL^)>> "%LOGFILE%"
)

rem ---------------------------------------------------------------------------
rem 3. process - always runs, only touches videos\raw\ clips not yet in videos\ready\
rem ---------------------------------------------------------------------------
call :run_step scripts\process.py
if not "!CODE!"=="0" (
    echo [run] WARNING: process exited with code !CODE!; continuing.
    echo [%DATE% %TIME%] WARNING process failed; continuing anyway.>> "%LOGFILE%"
    set "FAILED=1"
)

rem ---------------------------------------------------------------------------
rem 4. upload - only when both the script and OAuth secrets are present
rem ---------------------------------------------------------------------------
set "HAS_SECRETS=0"
if exist "%ROOT%\config\client_secrets.json" set "HAS_SECRETS=1"
if exist "%ROOT%\client_secrets.json" set "HAS_SECRETS=1"
if not exist "%ROOT%\scripts\upload.py" (
    echo [run] SKIP: upload script not found; nothing to upload.
    echo [%DATE% %TIME%] SKIP upload script not found.>> "%LOGFILE%"
) else if not "%HAS_SECRETS%"=="1" (
    echo [run] SKIP: client_secrets.json not found.
    echo [run]       Download your OAuth client ^(Desktop app^) from Google Cloud Console
    echo [run]       and save it as config\client_secrets.json, then run scripts\run.bat again.
    echo [%DATE% %TIME%] SKIP client_secrets.json not found.>> "%LOGFILE%"
) else (
    call :run_step scripts\upload.py
    if not "!CODE!"=="0" (
        echo [run] WARNING: upload exited with code !CODE!.
        echo [%DATE% %TIME%] WARNING upload failed.>> "%LOGFILE%"
        set "FAILED=1"
    )
)

if "!FAILED!"=="1" (
    echo [%DATE% %TIME%] END pipeline WITH FAILURES>> "%LOGFILE%"
    echo [run] Done with failures. See "%LOGFILE%"
    exit /b 1
)

echo [%DATE% %TIME%] END pipeline OK>> "%LOGFILE%"
echo [run] Done. See "%LOGFILE%"
exit /b 0

rem ---------------------------------------------------------------------------
rem :run_step <script> - runs a pipeline step, prints its output, and appends
rem the output plus exit code to the log. Sets CODE to the exit code.
rem ---------------------------------------------------------------------------
:run_step
echo [run] === %~1 ===
echo [%DATE% %TIME%] --- %~1 --->> "%LOGFILE%"
"%PY%" "%ROOT%\%~1" > "%STEPLOG%" 2>&1
set "CODE=!ERRORLEVEL!"
if exist "%STEPLOG%" (
    type "%STEPLOG%"
    type "%STEPLOG%" >> "%LOGFILE%"
    del /q "%STEPLOG%" >nul 2>&1
)
echo [%DATE% %TIME%] %~1 exit=!CODE!>> "%LOGFILE%"
exit /b 0




