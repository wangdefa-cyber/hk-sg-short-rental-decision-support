@echo off
setlocal
cd /d "%~dp0"
title Run Project Tests

if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] Virtual environment .venv not found.
    echo Please double-click the environment setup .bat script first.
    pause
    exit /b 1
)

".venv\Scripts\python.exe" -m pytest -q
echo.
pause
