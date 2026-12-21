@echo off
setlocal EnableExtensions
title Miranda Wi-Fi Guard - Demonstracao
cd /d "%~dp0"

echo ============================================================
echo  Miranda Wi-Fi Guard - auditoria defensiva autorizada
echo  Por Allan Miranda, Mirandadeveloper
echo ============================================================
echo.
echo Procurando o Python 3.10 ou mais novo neste computador...
echo.

set "PY_CMD="

py -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
if not errorlevel 1 set "PY_CMD=py -3"

if not defined PY_CMD (
    python -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
    if not errorlevel 1 set "PY_CMD=python"
)

if not defined PY_CMD goto :sem_python

echo Python encontrado: %PY_CMD%
%PY_CMD% --version
echo.
echo [1 de 2] Gerando a auditoria de demonstracao...
%PY_CMD% -m miranda_wifi_guard audit --demo
if errorlevel 1 goto :erro_demo

echo.
echo [2 de 2] Gerando o pacote profissional de demonstracao...
%PY_CMD% -m miranda_wifi_guard engagement --demo --output-dir reports-profissional
if errorlevel 1 goto :erro_engagement

if not exist "reports\dashboard.html" goto :erro_dashboard

echo.
echo ============================================================
echo  SUCESSO! A demonstracao foi gerada.
echo ============================================================
echo  Dashboard: %CD%\reports\dashboard.html
echo  Relatorio profissional: %CD%\reports-profissional\relatorio-executivo.html
echo.
echo Abrindo o dashboard no seu navegador...
start "" "%CD%\reports\dashboard.html"
echo.
echo Pode fechar esta janela depois de conferir o dashboard.
pause
exit /b 0

:sem_python
echo ============================================================
echo  PYTHON NAO ENCONTRADO
echo ============================================================
echo.
echo O Miranda Wi-Fi Guard precisa do Python 3.10 ou mais novo.
echo Nao use o atalho da Microsoft Store que aparece ao digitar python3.
echo.
echo Vou abrir a pagina oficial de download do Python para Windows:
echo https://www.python.org/downloads/windows/
echo.
echo Na instalacao, faca nesta ordem:
echo   1. Baixe o instalador do Python 3 para Windows.
echo   2. Abra o instalador.
echo   3. MARQUE a opcao "Add python.exe to PATH" na primeira tela.
echo   4. Clique em "Install Now" e aguarde terminar.
echo   5. Feche esta janela e de dois cliques em INICIAR.bat de novo.
echo.
start "" "https://www.python.org/downloads/windows/"
pause
exit /b 1

:erro_demo
echo.
echo ============================================================
echo  ERRO ao gerar a auditoria de demonstracao.
echo ============================================================
echo Confira se voce extraiu o ZIP inteiro e se o INICIAR.bat esta
echo na mesma pasta que README.md e a pasta miranda_wifi_guard.
echo Depois feche esta janela e tente de novo.
echo.
pause
exit /b 1

:erro_engagement
echo.
echo ============================================================
echo  ERRO ao gerar o pacote profissional de demonstracao.
echo ============================================================
echo A auditoria pode ter sido gerada, mas o pacote profissional nao.
echo Confira a mensagem de erro acima, feche esta janela e tente de novo.
echo.
pause
exit /b 1

:erro_dashboard
echo.
echo ============================================================
echo  ERRO: o dashboard nao foi encontrado.
echo ============================================================
echo Esperado em: %CD%\reports\dashboard.html
echo Confira a mensagem acima, feche esta janela e tente de novo.
echo.
pause
exit /b 1
