@echo off
cd /d "%~dp0.."
if not exist .venv\Scripts\python.exe (
    echo Rode scripts\instalar.bat primeiro.
    pause
    exit /b 1
)
.venv\Scripts\python.exe -m pip install -q -r requirements-dev.txt
.venv\Scripts\python.exe -m pytest
pause
