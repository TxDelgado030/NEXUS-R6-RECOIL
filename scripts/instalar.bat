@echo off
setlocal
cd /d "%~dp0.."
where py >nul 2>nul && (set "PY=py -3") || (set "PY=python")
%PY% -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>nul
if errorlevel 1 (
    echo O Python 3.10 ou mais novo nao foi encontrado.
    echo Baixe em https://www.python.org/downloads/ e marque "Add python.exe to PATH".
    pause
    exit /b 1
)
if not exist .venv\Scripts\python.exe (
    echo Criando o ambiente do projeto...
    %PY% -m venv .venv || goto :erro
)
echo Instalando as dependencias. Pode levar alguns minutos...
.venv\Scripts\python.exe -m pip install --upgrade pip -q
.venv\Scripts\python.exe -m pip install -r requirements.txt || goto :erro
echo.
echo Pronto. Abra o programa com scripts\iniciar.bat
pause
exit /b 0
:erro
echo.
echo A instalacao falhou. Veja a mensagem acima.
pause
exit /b 1
