@echo off
setlocal EnableExtensions DisableDelayedExpansion
chcp 65001 >nul
set "BASEDIR=%~dp0.."
for %%I in ("%BASEDIR%") do set "BASEDIR=%%~fI"
cd /d "%BASEDIR%"

set "BASEDIR=%~dp0"
if "%BASEDIR:~-1%"=="\" set "BASEDIR=%BASEDIR:~0,-1%"
set "VENV_PY=%BASEDIR%\.venv\Scripts\python.exe"
set "HOOK_PY=%BASEDIR%\scripts\add_hook.py"
set "READY_DIR=%BASEDIR%\ready"
set "FINAL_DIR=%BASEDIR%\final"

title ROMAN - ADD HOOK

call :banner
call :preflight
if errorlevel 1 goto :fatal

:main_loop
call :list_videos
if errorlevel 1 goto :fatal
call :select_video
if errorlevel 1 goto :main_loop
call :get_hook
if errorlevel 1 goto :main_loop
call :run_hook
echo.
call :ask_again
if /i "%AGAIN%"=="Y" goto :main_loop

echo.
echo Goodbye.
echo.
pause
exit /b 0

:fatal
echo.
pause
exit /b 1

:banner
echo.
echo ========================================
echo           ROMAN - ADD HOOK
echo ========================================
echo.
exit /b 0

:preflight
if not exist "%VENV_PY%" (
    echo [ERROR] Python venv not found:
    echo         %VENV_PY%
    echo.
    echo Please create/install the .venv first.
    exit /b 1
)
if not exist "%HOOK_PY%" (
    echo [ERROR] add_hook.py not found:
    echo         %HOOK_PY%
    exit /b 1
)
if not exist "%READY_DIR%" (
    echo [ERROR] Folder "ready" not found:
    echo         %READY_DIR%
    echo.
    echo Create the folder and put rendered .mp4 videos inside it.
    exit /b 1
)
if not exist "%FINAL_DIR%" mkdir "%FINAL_DIR%"
if errorlevel 1 (
    echo [ERROR] Could not create final folder:
    echo         %FINAL_DIR%
    exit /b 1
)
where ffmpeg >nul 2>nul
if errorlevel 1 (
    echo [WARNING] ffmpeg was not found on PATH. Rendering may fail.
    echo.
)
exit /b 0

:list_videos
set "COUNT=0"
for /f "delims=" %%F in ('dir /b /a:-d /o:n "%READY_DIR%\*.mp4" 2^>nul') do (
    call :add_file "%%F"
)
if "%COUNT%"=="0" (
    echo [ERROR] No .mp4 videos found in:
    echo         %READY_DIR%
    echo.
    echo Put your rendered videos in the ready folder, then try again.
    exit /b 1
)
echo Available videos:
echo.
for /L %%I in (1,1,%COUNT%) do call :print_file %%I
echo.
exit /b 0

:select_video
set "CHOICE="
set /p "CHOICE=Select video number: "
if not defined CHOICE (
    echo [ERROR] Please enter a video number.
    echo.
    exit /b 1
)
for /f "tokens=1 delims= " %%A in ("%CHOICE%") do set "CHOICE=%%A"
for /f "delims=0123456789" %%X in ("%CHOICE%") do (
    echo [ERROR] Invalid selection: "%CHOICE%". Enter a number from the list.
    echo.
    exit /b 1
)
set "CHOICE_N=%CHOICE%"
:strip_leading_zeros
if not "%CHOICE_N%"=="0" if "%CHOICE_N:~0,1%"=="0" set "CHOICE_N=%CHOICE_N:~1%" & goto :strip_leading_zeros
set /a CHOICE_N=%CHOICE_N%
if %CHOICE_N% LSS 1 (
    echo [ERROR] Invalid selection: "%CHOICE%". Enter a number from the list.
    echo.
    exit /b 1
)
if %CHOICE_N% GTR %COUNT% (
    echo [ERROR] Invalid selection: "%CHOICE%". Enter a number from the list.
    echo.
    exit /b 1
)
call set "SELECTED_NAME=%%FILE_%CHOICE_N%%%"
set "SELECTED_PATH=%READY_DIR%\%SELECTED_NAME%"
if not exist "%SELECTED_PATH%" (
    echo [ERROR] Selected file no longer exists:
    echo         %SELECTED_PATH%
    echo.
    exit /b 1
)
echo.
echo Selected: %SELECTED_NAME%
exit /b 0

:get_hook
echo.
echo Enter your hook caption:
set "HOOKFILE=%TEMP%\roman_hook_%RANDOM%%RANDOM%%RANDOM%.txt"
if exist "%HOOKFILE%" del /q "%HOOKFILE%" >nul 2>nul
set "ROMAN_HOOKFILE=%HOOKFILE%"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; [Console]::OutputEncoding=[System.Text.Encoding]::UTF8; [Console]::Write('> '); $t=[Console]::In.ReadLine(); if($null -eq $t){ $t='' }; [IO.File]::WriteAllText($env:ROMAN_HOOKFILE,$t,[System.Text.UTF8Encoding]::new($false))"
set "ROMAN_HOOKFILE="
if errorlevel 1 (
    echo [ERROR] Could not read hook text.
    if exist "%HOOKFILE%" del /q "%HOOKFILE%" >nul 2>nul
    exit /b 1
)
if not exist "%HOOKFILE%" (
    echo [ERROR] Could not read hook text.
    exit /b 1
)
for %%A in ("%HOOKFILE%") do set "HOOKSIZE=%%~zA"
if "%HOOKSIZE%"=="0" (
    echo [ERROR] Hook text cannot be empty.
    del /q "%HOOKFILE%" >nul 2>nul
    echo.
    exit /b 1
)
rem Check for whitespace-only input via Python (handles spaces/tabs)
"%VENV_PY%" -c "import sys,pathlib; t=pathlib.Path(sys.argv[1]).read_text(encoding='utf-8').strip(); sys.exit(0 if t else 2)" "%HOOKFILE%" >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Hook text cannot be empty.
    del /q "%HOOKFILE%" >nul 2>nul
    echo.
    exit /b 1
)
exit /b 0

:run_hook
echo.
set "OUT_PATH=%FINAL_DIR%\%SELECTED_NAME%"
set "SAFE_OUT=%OUT_PATH%"
if not exist "%OUT_PATH%" goto :do_run
echo [INFO] Output already exists:
echo        %OUT_PATH%
call :next_available_name "%OUT_PATH%"
echo [INFO] Will save as:
echo        %SAFE_OUT%
echo.

:do_run
echo Processing video...
echo.
set "PYTHONIOENCODING=utf-8"
set "PYTHONUTF8=1"
"%VENV_PY%" "%HOOK_PY%" "%SELECTED_PATH%" --hook-file "%HOOKFILE%" -o "%SAFE_OUT%"
set "RUN_EXIT=%ERRORLEVEL%"
del /q "%HOOKFILE%" >nul 2>nul

if not "%RUN_EXIT%"=="0" (
    echo.
    echo [FAILED] Could not add hook. See error message above.
    exit /b 1
)

for %%A in ("%SAFE_OUT%") do set "SAFE_NAME=%%~nxA"
echo.
echo [SUCCESS] Hook added successfully!
echo.
echo Output saved to: final\%SAFE_NAME%
echo.
exit /b 0

:ask_again
set "AGAIN="
set /p "AGAIN=Do you want to process another video? [Y/N]: "
if /i "%AGAIN%"=="Y" exit /b 0
if /i "%AGAIN%"=="N" exit /b 0
echo Please answer Y or N.
goto :ask_again

:next_available_name
set "NA_PATH=%~1"
set "NA_DIR=%~dp1"
set "NA_NAME=%~n1"
set "NA_EXT=%~x1"
set /a NA_N=1
:next_available_name_loop
set "SAFE_OUT=%NA_DIR%%NA_NAME%_%NA_N%%NA_EXT%"
if exist "%SAFE_OUT%" (
    set /a NA_N+=1
    goto :next_available_name_loop
)
exit /b 0

:add_file
set /a COUNT+=1
set "FILE_%COUNT%=%~1"
exit /b 0

:print_file
set "IDX=%~1"
call set "FNAME=%%FILE_%IDX%%%"
echo [%IDX%] %FNAME%
exit /b 0


