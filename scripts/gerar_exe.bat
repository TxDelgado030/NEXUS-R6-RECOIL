@echo off
cd /d "%~dp0.."
if not exist .venv\Scripts\python.exe (
    echo Rode scripts\instalar.bat primeiro.
    pause
    exit /b 1
)
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt || goto :erro
.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean nexus.spec || goto :erro
echo.
echo Pronto: dist\NexusR6\NexusR6.exe
echo Para levar a outro PC, copie a pasta dist\NexusR6 inteira.
pause
exit /b 0
:erro
echo.
echo Nao foi possivel gerar o executavel. Veja a mensagem acima.
pause
exit /b 1
