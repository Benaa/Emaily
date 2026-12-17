@echo off
setlocal
cd /d "%~dp0"
set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
"%PY%" -c "import flask,jsonschema" >nul 2>nul
if errorlevel 1 (
  python -m venv .venv || goto failed
  .venv\Scripts\python.exe -m pip install -r requirements.txt || goto failed
  set "PY=.venv\Scripts\python.exe"
)
"%PY%" launch.py
if errorlevel 1 goto failed
exit /b
:failed
echo Overte instalaci Pythonu 3.12 nebo 3.13 a pripojeni k internetu.
pause
exit /b 1
