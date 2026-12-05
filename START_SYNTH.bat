@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"

where python >nul 2>&1
if errorlevel 1 (
  echo Python was not found. Install Python 3, then run this file again.
  pause
  exit /b 1
)

echo Kids synth configurator: http://localhost:5000
start "" cmd /c "ping -n 3 127.0.0.1 >nul & start http://localhost:5000"
python "%~dp0backend\server.py"
if errorlevel 1 (
  echo.
  echo The configurator stopped because of an error.
  pause
)
