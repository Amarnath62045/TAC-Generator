@echo off
setlocal
set "PY_EXE="
python --version >nul 2>&1 && set "PY_EXE=python"
if "%PY_EXE%"=="" if exist "%LOCALAPPDATA%\Programs\Python\Python313\python.exe" set "PY_EXE=%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
if "%PY_EXE%"=="" (
    echo Python 3 was not found on PATH or in AppData\Local\Programs\Python\Python313.
    pause
    exit /b 1
)
"%PY_EXE%" "%~dp0main.py" --web --port 8080
