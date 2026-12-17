@echo off
rem ===========================================================================
rem  roman pipeline runner
rem    fetch.py        -> downloads a new clip into raw\   (no cooldown)
rem    find_moments.py -> (optional) scan VOD, cut top windows into raw\
rem    process.py      -> renders raw\ clips into ready\   (subtitles + 9:16)
rem    upload.py       -> uploads one ready\ clip          (3h cooldown, needs OAuth)
rem
rem  Usage: run.bat [VOD_URL] [extra find_moments.py flags...]
rem  If no VOD_URL is given, you are prompted; Enter skips to process.py.
rem
rem  Every step's stdout/stderr, exit code and timestamp is appended to
rem  logs\pipeline.log. Exit codes: 0 = ok, 1 = a step failed or setup broke.
rem ===========================================================================
setlocal EnableExtensions EnableDelayedExpansion
chcp 65001 >nul 2>&1

rem Run from this script's folder no matter where it was invoked from.
cd /d "%~dp0"

set "PY=%~dp0.venv\Scripts\python.exe"
set "LOGDIR=%~dp0logs"
set "LOGFILE=%~dp0logs\pipeline.log"
set "STEPLOG=%~dp0logs\step.tmp"
set "FAILED=0"

rem Force UTF-8 + unbuffered output so anything printed (even Japanese
rem subtitle text) is written to the log without a UnicodeEncodeError.
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
set "PYTHONUNBUFFERED=1"

rem Keep Hugging Face / faster-whisper model downloads on D: instead of C:.
set "HF_HOME=D:\data\whisper"
set "HUGGINGFACE_HUB_CACHE=D:\data\whisper\hub"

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
call :run_step fetch.py
if not "!CODE!"=="0" (
    echo [run] WARNING: fetch.py exited with code !CODE!; continuing.
    echo [%DATE% %TIME%] WARNING fetch.py failed; continuing anyway.>> "%LOGFILE%"
    set "FAILED=1"
)

rem ---------------------------------------------------------------------------
rem 2. find_moments.py - optional VOD scan/cut into raw\ (before process)
rem ---------------------------------------------------------------------------
if defined VOD_URL (
    echo [run] === find_moments.py ===
    echo [%DATE% %TIME%] START find_moments.py>> "%LOGFILE%"
    "%PY%" "%~dp0find_moments.py" "!VOD_URL!" --cut --top 5 --window 25 --min-gap 600 !VOD_EXTRA! > "%STEPLOG%" 2>&1
    set "CODE=!ERRORLEVEL!"
    if exist "%STEPLOG%" (
        type "%STEPLOG%"
        type "%STEPLOG%" >> "%LOGFILE%"
        del /q "%STEPLOG%" >nul 2>&1
    )
    echo [%DATE% %TIME%] find_moments.py exit=!CODE!>> "%LOGFILE%"
    if not "!CODE!"=="0" (
        echo [run] WARNING: find_moments.py exited with code !CODE!; continuing.
        echo [%DATE% %TIME%] WARNING find_moments.py failed; continuing anyway.>> "%LOGFILE%"
        set "FAILED=1"
    )
) else (
    echo [run] SKIP: no VOD URL provided; skipping find_moments.py.
    echo [%DATE% %TIME%] SKIP find_moments.py ^(no VOD URL^)>> "%LOGFILE%"
)

rem ---------------------------------------------------------------------------
rem 3. process.py - always runs, only touches raw\ clips not yet in ready\
rem ---------------------------------------------------------------------------
call :run_step process.py
if not "!CODE!"=="0" (
    echo [run] WARNING: process.py exited with code !CODE!; continuing.
    echo [%DATE% %TIME%] WARNING process.py failed; continuing anyway.>> "%LOGFILE%"
    set "FAILED=1"
)

rem ---------------------------------------------------------------------------
rem 3. upload.py - only when both the script and OAuth secrets are present
rem ---------------------------------------------------------------------------
if not exist "%~dp0upload.py" (
    echo [run] SKIP: upload.py not found; nothing to upload.
    echo [%DATE% %TIME%] SKIP upload.py not found.>> "%LOGFILE%"
) else if not exist "%~dp0client_secrets.json" (
    echo [run] SKIP: client_secrets.json not found.
    echo [run]       Download your OAuth client ^(Desktop app^) from Google Cloud Console
    echo [run]       and save it as client_secrets.json, then run run.bat again.
    echo [%DATE% %TIME%] SKIP client_secrets.json not found.>> "%LOGFILE%"
) else (
    call :run_step upload.py
    if not "!CODE!"=="0" (
        echo [run] WARNING: upload.py exited with code !CODE!.
        echo [%DATE% %TIME%] WARNING upload.py failed.>> "%LOGFILE%"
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
"%PY%" "%~dp0%~1" > "%STEPLOG%" 2>&1
set "CODE=!ERRORLEVEL!"
if exist "%STEPLOG%" (
    type "%STEPLOG%"
    type "%STEPLOG%" >> "%LOGFILE%"
    del /q "%STEPLOG%" >nul 2>&1
)
echo [%DATE% %TIME%] %~1 exit=!CODE!>> "%LOGFILE%"
exit /b 0
