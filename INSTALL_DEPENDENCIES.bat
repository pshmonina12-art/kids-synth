@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"

echo.
echo Kids synth — downloading dependencies
echo.

where python >nul 2>&1
if errorlevel 1 (
  echo Python was not found.
  echo Install Python 3 from https://www.python.org/downloads/
  echo and turn on "Add python.exe to PATH", then run this file again.
  pause
  exit /b 1
)

echo [1/3] Python packages: Flask, NumPy, SciPy
python -m pip install --upgrade pip
if errorlevel 1 goto :fail
python -m pip install -r "%~dp0backend\requirements.txt"
if errorlevel 1 goto :fail
python -m pip install "numpy" "scipy"
if errorlevel 1 goto :fail

if exist "%~dp0arduino-cli.exe" (
  echo.
  echo [2/3] arduino-cli.exe is already in this folder.
) else (
  echo.
  echo [2/3] Downloading Arduino CLI...
  powershell -NoProfile -ExecutionPolicy Bypass -Command ^
    "$ErrorActionPreference = 'Stop';" ^
    "$zip = Join-Path $env:TEMP 'arduino-cli-kids-synth.zip';" ^
    "$url = 'https://downloads.arduino.cc/arduino-cli/arduino-cli_latest_Windows_64bit.zip';" ^
    "Invoke-WebRequest -Uri $url -OutFile $zip;" ^
    "Expand-Archive -Path $zip -DestinationPath '%~dp0.' -Force;" ^
    "Remove-Item -LiteralPath $zip -Force"
  if errorlevel 1 goto :fail
  if not exist "%~dp0arduino-cli.exe" (
    echo The Arduino CLI archive did not contain arduino-cli.exe.
    goto :fail
  )
)

echo.
echo [3/3] Arduino AVR core and Mozzi library
"%~dp0arduino-cli.exe" core update-index
if errorlevel 1 goto :fail
"%~dp0arduino-cli.exe" core install arduino:avr
if errorlevel 1 goto :fail
"%~dp0arduino-cli.exe" lib install "Mozzi"
if errorlevel 1 goto :fail

echo.
echo Dependencies are installed.
echo Start the configurator with START_SYNTH.bat
echo.
pause
exit /b 0

:fail
echo.
echo Setup stopped because of an error.
pause
exit /b 1
