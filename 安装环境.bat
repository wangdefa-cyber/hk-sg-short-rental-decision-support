@echo off
setlocal
cd /d "%~dp0"
title Install Python Environment

echo Checking Python 3.11...
py -3.11 --version >nul 2>nul
if not errorlevel 1 goto create_venv

python --version >nul 2>nul
if errorlevel 1 (
    echo.
    echo [ERROR] Python 3.11 was not found.
    echo Install 64-bit Python 3.11 and enable "Add Python to PATH".
    echo.
    pause
    exit /b 1
)
python -m venv .venv
goto install

:create_venv
py -3.11 -m venv .venv

:install
if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] Failed to create .venv.
    pause
    exit /b 1
)

echo Updating pip...
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto failed

echo Installing project dependencies...
".venv\Scripts\python.exe" -m pip install -r requirements-dev.txt
if errorlevel 1 goto failed

echo.
echo Environment installed successfully.
echo Next step: double-click the startup .bat script in this folder to launch the web application.
echo.
pause
exit /b 0

:failed
echo.
echo Dependency installation failed. Check the network and retry.
pause
exit /b 1
