@echo off
setlocal
cd /d "%~dp0"

rem default: run without console; "debug" keeps console for logs
set "EXE=pythonw.exe"
if /i "%~1"=="debug" set "EXE=python.exe"

set "PY="
call :check "%CD%\..\.venv\Scripts"
call :check "%CD%\.venv\Scripts"
call :check "%LOCALAPPDATA%\Programs\Python\Python312"
call :check "%LOCALAPPDATA%\Programs\Python\Python311"
call :check "%ProgramFiles%\Python312"

if not defined PY (
  echo [ERROR] No Python with Pillow, numpy and tkinter found.
  echo Install Python 3.10+ and run: pip install -r requirements.txt
  pause
  exit /b 1
)

start "" "%PY%\%EXE%" "%~dp0main.py"
exit /b 0

:check
if defined PY exit /b 0
if not exist "%~1\python.exe" exit /b 0
if not exist "%~1\%EXE%" exit /b 0
"%~1\python.exe" -c "import PIL, numpy, tkinter" >nul 2>&1
if errorlevel 1 exit /b 0
set "PY=%~1"
exit /b 0
