@echo off
setlocal EnableExtensions
title Miranda Wi-Fi Guard - Sistema local
cd /d "%~dp0"
set "LOG=%CD%\iniciar-log.txt"
echo Miranda Wi-Fi Guard - inicio em %DATE% %TIME% > "%LOG%"

echo ============================================================
echo  Miranda Wi-Fi Guard - sistema local de auditoria defensiva
echo  Por Allan Miranda, Mirandadeveloper
echo ============================================================
echo.
echo Este arquivo faz tudo sozinho:
echo   1. Procura o Python 3.10 ou mais novo.
echo   2. Se nao tiver, instala o Python 3.12 oficial.
echo   3. Confere as dependencias do projeto.
echo   4. Abre o SISTEMA LOCAL no navegador, em 127.0.0.1.
echo   5. No sistema voce escaneia redes reais ao vivo, seleciona
echo      um Wi-Fi, ve vulnerabilidades, graficos e testes.
echo   6. Avisa se houver versao nova no GitHub, sem baixar nada.
echo   7. Se o sistema nao abrir, gera relatorio/demo de reserva.
echo.
echo O projeto nao usa bibliotecas externas. Se um dia existir
echo um arquivo requirements.txt, ele sera instalado aqui.
echo.

call :procurar_python
if defined PY_CMD goto :rodar

echo Python nao encontrado. Vou instalar automaticamente.
echo Isso precisa de internet e pode levar alguns minutos.
echo Se o Windows pedir permissao, clique em Sim.
echo.

where winget >nul 2>&1
if errorlevel 1 goto :fallback_download

echo Instalando pelo winget oficial da Microsoft...
winget install -e --id Python.Python.3.12 --source winget --scope user --silent --accept-package-agreements --accept-source-agreements >> "%LOG%" 2>&1
set "WINGET_RC=%ERRORLEVEL%"
echo winget terminou com codigo %WINGET_RC%. >> "%LOG%"

call :atualizar_path
call :procurar_python
if defined PY_CMD goto :rodar

echo O winget nao concluiu. Vou tentar o instalador oficial do python.org.
echo.

:fallback_download
set "PY_URL=https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe"
set "PY_INSTALLER=%TEMP%\python-3.12.10-amd64.exe"
echo Baixando o instalador oficial:
echo %PY_URL%
powershell -NoProfile -ExecutionPolicy Bypass -Command "[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri '%PY_URL%' -OutFile '%PY_INSTALLER%' -UseBasicParsing" >> "%LOG%" 2>&1
if errorlevel 1 (
    echo PowerShell nao baixou. Tentando com curl...
    curl -L --fail -o "%PY_INSTALLER%" "%PY_URL%" >> "%LOG%" 2>&1
)
if not exist "%PY_INSTALLER%" goto :erro_instalacao

echo Instalando o Python 3.12 para o seu usuario...
echo Se o Windows pedir permissao, clique em Sim.
"%PY_INSTALLER%" /passive PrependPath=1 Include_launcher=1 InstallAllUsers=0 >> "%LOG%" 2>&1
set "INSTALL_RC=%ERRORLEVEL%"
echo Instalador python.org terminou com codigo %INSTALL_RC%. >> "%LOG%"

call :atualizar_path
call :procurar_python
if defined PY_CMD goto :rodar
goto :erro_instalacao

:rodar
echo.
echo Python pronto: %PY_CMD%
%PY_CMD% --version
%PY_CMD% --version >> "%LOG%" 2>&1
echo.

if exist "requirements.txt" (
    echo Instalando dependencias de requirements.txt...
    %PY_CMD% -m pip install --user -r requirements.txt >> "%LOG%" 2>&1
    if errorlevel 1 goto :erro_dependencias
    echo Dependencias instaladas.
) else (
    echo Dependencias: nenhuma externa. Nada para baixar.
)
echo.
echo Conferindo se ha versao nova publicada no GitHub...
echo Isso so avisa. Nada e baixado nem substituido sozinho.
%PY_CMD% -m miranda_wifi_guard check-update --quiet
echo.

echo Abrindo o SISTEMA LOCAL Miranda Wi-Fi Guard...
echo Ele roda somente neste computador, em http://127.0.0.1:8765/
echo O navegador abre sozinho. Para encerrar, feche esta janela
echo ou pressione Ctrl+C aqui.
echo.
echo No sistema: clique em "Escanear redes reais agora", ligue a
echo atualizacao automatica se quiser, e clique num Wi-Fi para
echo analisar vulnerabilidades, graficos e testes defensivos.
echo.
%PY_CMD% -m miranda_wifi_guard serve --port 8765
if not errorlevel 1 goto :fim_ok

echo.
echo ============================================================
echo  O SISTEMA LOCAL NAO ABRIU. GERANDO RESERVA...
echo ============================================================
echo Vou listar as redes reais e gerar o dashboard em arquivo.
echo Se o scan falhar, gero DEMO FICTICIA rotulada e explico.
echo.
%PY_CMD% -m miranda_wifi_guard audit --scan
if not errorlevel 1 goto :reserva_ok
echo.
echo Scan real nao listou redes. Confira Wi-Fi ligado, servico
echo WLAN, driver e Privacidade e seguranca ^> Localizacao.
echo Gerando DEMO FICTICIA rotulada so para conhecer a tela...
%PY_CMD% -m miranda_wifi_guard audit --demo
if errorlevel 1 goto :erro_demo

:reserva_ok
%PY_CMD% -m miranda_wifi_guard engagement --demo --output-dir reports-profissional
if not exist "reports\dashboard.html" goto :erro_dashboard
echo.
echo Dashboard de reserva: %CD%\reports\dashboard.html
start "" "%CD%\reports\dashboard.html"
pause
exit /b 0

:fim_ok
echo.
echo Sistema encerrado. Seus dados locais ficaram salvos.
pause
exit /b 0

:procurar_python
set "PY_CMD="
py -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
if not errorlevel 1 set "PY_CMD=py -3"
if defined PY_CMD exit /b 0
python -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
if not errorlevel 1 set "PY_CMD=python"
if defined PY_CMD exit /b 0
if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" (
    "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
    if not errorlevel 1 set "PY_CMD="%LOCALAPPDATA%\Programs\Python\Python312\python.exe""
)
if defined PY_CMD exit /b 0
if exist "%LOCALAPPDATA%\Programs\Python\Launcher\py.exe" (
    "%LOCALAPPDATA%\Programs\Python\Launcher\py.exe" -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
    if not errorlevel 1 set "PY_CMD="%LOCALAPPDATA%\Programs\Python\Launcher\py.exe" -3"
)
exit /b 0

:atualizar_path
set "PATH=%LOCALAPPDATA%\Programs\Python\Python312;%LOCALAPPDATA%\Programs\Python\Python312\Scripts;%LOCALAPPDATA%\Programs\Python\Launcher;%PATH%"
exit /b 0

:erro_instalacao
echo.
echo ============================================================
echo  NAO CONSEGUI INSTALAR O PYTHON AUTOMATICAMENTE
echo ============================================================
echo.
echo Confira sua internet, aceite a permissao do Windows se ela
echo aparecer e tente de novo com dois cliques em INICIAR.bat.
echo Antivirus ou rede da empresa tambem podem bloquear.
echo.
echo Detalhes ficaram no log: %LOG%
echo Plano B manual: https://www.python.org/downloads/windows/
echo Na instalacao manual, marque "Add python.exe to PATH".
echo.
start "" "https://www.python.org/downloads/windows/"
pause
exit /b 1

:erro_dependencias
echo.
echo ERRO ao instalar dependencias. Veja o log: %LOG%
pause
exit /b 1

:erro_demo
echo.
echo ERRO ao gerar auditoria/demo. Confira se extraiu o ZIP inteiro
echo e se INICIAR.bat esta junto de README.md e miranda_wifi_guard.
echo Log: %LOG%
pause
exit /b 1

:erro_dashboard
echo.
echo ERRO: dashboard nao encontrado em %CD%\reports\dashboard.html
echo Log: %LOG%
pause
exit /b 1
