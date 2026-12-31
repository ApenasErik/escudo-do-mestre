@echo off
chcp 65001 >nul
setlocal EnableExtensions DisableDelayedExpansion
title Gerar EXE - Escudo do Mestre - Jogador
pushd "%~dp0"
if errorlevel 1 goto erro
if not exist "escudo_jogador.py" goto incompleto
if not exist "gurps\app.py" goto incompleto
if not exist "requirements.txt" goto incompleto

echo Preparando o ambiente de compilacao...
if exist ".venv_build\Scripts\python.exe" goto instalar
where py >nul 2>nul
if errorlevel 1 goto usar_python
py -3 -m venv ".venv_build"
if errorlevel 1 goto erro
goto instalar

:usar_python
where python >nul 2>nul
if errorlevel 1 goto sem_python
python -m venv ".venv_build"
if errorlevel 1 goto erro

:instalar
".venv_build\Scripts\python.exe" -c "import sys; print(sys.version); sys.exit(0 if sys.version_info >= (3, 10) else 1)"
if errorlevel 1 goto versao_invalida
".venv_build\Scripts\python.exe" -m pip install --upgrade -r "requirements.txt" pyinstaller
if errorlevel 1 goto erro

echo Gerando o executavel da edicao Jogador. Aguarde a conclusao...
".venv_build\Scripts\python.exe" -m PyInstaller --noconfirm --clean --onedir --windowed --collect-data customtkinter --icon assets\escudo-do-mestre.ico --add-data "assets;assets" --name "Escudo do Mestre — Jogador" escudo_jogador.py
if errorlevel 1 goto erro
if not exist "dist\Escudo do Mestre — Jogador\Escudo do Mestre — Jogador.exe" goto erro

echo.
echo CONCLUIDO: dist\Escudo do Mestre — Jogador\Escudo do Mestre — Jogador.exe
echo Nao separe o .exe da pasta (DLLs ao lado).
echo Os dados do jogador ficam em %%APPDATA%%\Escudo do Mestre — Jogador\dados-jogador,
echo separados dos dados da versao completa.
echo Para gerar o instalador, rode o Inno Setup 6 em instalador-jogador.iss.
popd
pause
exit /b 0

:incompleto
echo Extraia TODO o ZIP antes de executar este arquivo.
goto erro

:sem_python
echo Python nao foi encontrado. Instale Python 3.10 ou superior para Windows.
echo Depois execute novamente este arquivo.
goto erro

:versao_invalida
echo E necessario Python 3.10 ou superior. Recomendado: Python 3.12.
echo Se atualizou o Python, renomeie .venv_build para recriar o ambiente.
goto erro

:erro
echo.
echo A compilacao nao foi concluida. Copie a mensagem de erro exibida acima.
popd
pause
exit /b 1
