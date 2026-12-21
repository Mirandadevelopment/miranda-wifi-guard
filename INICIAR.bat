@echo off
setlocal EnableExtensions
title Miranda Wi-Fi Guard - Redes reais
cd /d "%~dp0"
set "LOG=%CD%\iniciar-log.txt"
echo Miranda Wi-Fi Guard - inicio em %DATE% %TIME% > "%LOG%"

echo ============================================================
echo  Miranda Wi-Fi Guard - auditoria defensiva autorizada
echo  Por Allan Miranda, Mirandadeveloper
echo ============================================================
echo.
echo Este arquivo faz tudo sozinho:
echo   1. Procura o Python 3.10 ou mais novo.
echo   2. Se nao tiver, instala o Python 3.12 oficial.
echo   3. Confere as dependencias do projeto.
echo   4. Lista as REDES REAIS visiveis neste Windows e abre o dashboard.
echo   5. Se o scan falhar, gera DEMO FICTICIA rotulada e explica o motivo.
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
echo winget install -e --id Python.Python.3.12 --source winget --scope user --silent --accept-package-agreements --accept-source-agreements >> "%LOG%"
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
echo Download: %PY_URL% para %PY_INSTALLER% >> "%LOG%"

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

echo [1 de 2] Listando REDES REAIS visiveis neste Windows...
echo Somente leitura pelo netsh: nao conecta e nao testa senha.
%PY_CMD% -m miranda_wifi_guard audit --scan
if not errorlevel 1 goto :scan_ok

echo.
echo ============================================================
echo  SCAN REAL NAO LISTOU REDES NESTE COMPUTADOR
echo ============================================================
echo Confira Wi-Fi ligado, adaptador/driver e, no Windows 11,
echo Privacidade e seguranca ^> Localizacao.
echo Para voce conhecer a tela, vou gerar agora uma
echo DEMO FICTICIA, claramente rotulada. Nao sao redes reais.
echo.
%PY_CMD% -m miranda_wifi_guard audit --demo
if errorlevel 1 goto :erro_demo

:scan_ok
echo.
echo [2 de 2] Gerando o pacote profissional de demonstracao ficticia...
%PY_CMD% -m miranda_wifi_guard engagement --demo --output-dir reports-profissional
if errorlevel 1 goto :erro_engagement

if not exist "reports\dashboard.html" goto :erro_dashboard

echo.
echo ============================================================
echo  SUCESSO! Dashboard gerado. Confira no topo se e rede real ou demo.
echo ============================================================
echo  Dashboard: %CD%\reports\dashboard.html
echo  Relatorio profissional: %CD%\reports-profissional\relatorio-executivo.html
echo  Log desta execucao: %LOG%
echo.
echo Abrindo o dashboard no seu navegador...
start "" "%CD%\reports\dashboard.html"
echo.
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

:erro_engagement
echo.
echo ERRO ao gerar o pacote profissional. Veja a mensagem acima.
echo Log: %LOG%
pause
exit /b 1

:erro_dashboard
echo.
echo ERRO: dashboard nao encontrado em %CD%\reports\dashboard.html
echo Log: %LOG%
pause
exit /b 1
