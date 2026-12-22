@echo off
setlocal
title AI Ops Brain - Starting...
echo.
echo  ========================================
echo   AI Ops Brain
echo  ========================================
echo.

REM ---- Check if launched in install mode ----
if "%~1"=="--install" goto do_install

REM ---- Check if Docker is installed ----
where docker 1>NUL 2>NUL
if %errorlevel% equ 0 goto docker_installed

REM Docker not installed -- check if we already have admin rights
net session 1>NUL 2>NUL
if %errorlevel% equ 0 goto do_install

REM Not admin -- need elevation to install Docker
echo  [--] Docker Desktop is not installed.
echo.
echo  Docker is required to run AI Ops Brain.
echo  A Windows permission prompt will appear to
echo  allow the installation.
echo.
echo  Press any key to begin installation...
pause 1>NUL

REM Self-elevate via VBScript
set "vbs=%temp%\aiops_getadmin.vbs"
echo Set S = CreateObject("Shell.Application") > "%vbs%"
echo S.ShellExecute "cmd.exe", "/c """"%~f0"""" --install", "", "runas", 1 >> "%vbs%"
wscript //nologo "%vbs%"
del /f /q "%vbs%" 1>NUL 2>NUL
exit /b 0

REM ========================================================
REM  Install Docker + WSL2, then continue to startup
REM ========================================================
:do_install
title AI Ops Brain - Installing Prerequisites
echo  [--] Docker Desktop is not installed. Installing...
echo.

REM Verify we have admin
net session 1>NUL 2>NUL
if %errorlevel% neq 0 goto need_admin
goto have_admin

:need_admin
echo  [!!] Administrator permission is required to install Docker.
echo       Right-click this file and select
echo       "Run as administrator" to try again.
echo.
pause
exit /b 1

:have_admin
REM Check again (may have been installed between clicks)
where docker 1>NUL 2>NUL
if %errorlevel% equ 0 goto install_check_wsl

REM ---- Install Docker from bundled installer ----
if exist "%~dp0installers\DockerDesktopInstaller.exe" goto install_from_bundle
goto install_from_winget

:install_from_bundle
echo  Installing Docker Desktop from included installer...
echo  (This may take 5-10 minutes)
echo.
"%~dp0installers\DockerDesktopInstaller.exe" install --quiet --accept-license
if %errorlevel% neq 0 goto docker_install_failed
echo.
echo  [OK] Docker Desktop installed
goto install_check_wsl

:install_from_winget
REM Fallback: try winget if bundled installer is missing
winget --version 1>NUL 2>NUL
if %errorlevel% neq 0 goto no_installer

echo  Bundled installer not found. Installing via winget...
echo  (This may take 5-10 minutes)
echo.
winget install -e --id Docker.DockerDesktop --accept-source-agreements --accept-package-agreements
if %errorlevel% neq 0 goto docker_install_failed
echo.
echo  [OK] Docker Desktop installed
goto install_check_wsl

:no_installer
echo  [!!] Docker installer not found.
echo       Expected: installers\DockerDesktopInstaller.exe
echo       Please re-download the AI Ops Brain demo package.
echo.
pause
exit /b 1

:docker_install_failed
echo.
echo  [!!] Docker Desktop installation failed.
echo       Try running the installer manually:
echo       installers\DockerDesktopInstaller.exe
echo.
pause
exit /b 1

:install_check_wsl
echo  Checking for WSL2...
wsl --status 1>NUL 2>NUL
if %errorlevel% equ 0 goto wsl_ready

echo  [--] WSL2 not found. Installing...
wsl --install --no-distribution
if %errorlevel% neq 0 goto wsl_install_failed
echo  [OK] WSL2 installed
echo.
echo  ========================================
echo   Almost there!
echo  ========================================
echo.
echo   WSL2 was just installed and requires a
echo   restart. Please restart your computer,
echo   then double-click "Start AI Ops Brain.bat"
echo   again to launch the demo.
echo.
pause
exit /b 0

:wsl_install_failed
echo  [!!] WSL2 installation failed.
echo       Your Windows version may not support WSL2.
echo       Docker Desktop requires Windows 10 build 19041+
echo       or Windows 11.
echo.
pause
exit /b 1

:wsl_ready
echo  [OK] WSL2 is available

REM Add Docker to PATH for this session
set "PATH=%PATH%;C:\Program Files\Docker\Docker\resources\bin"

REM Verify docker command works now
where docker 1>NUL 2>NUL
if %errorlevel% equ 0 goto docker_path_ok
echo.
echo  [--] Docker installed but not yet on system PATH.
echo       Please close this window and double-click
echo       "Start AI Ops Brain.bat" again.
echo.
pause
exit /b 0

:docker_path_ok
echo  [OK] Docker is ready
echo.
title AI Ops Brain - Starting...
goto docker_installed

REM ========================================================
REM  Normal startup (Docker is installed)
REM ========================================================
:docker_installed

REM Check if Docker is running
docker version 1>NUL 2>NUL
if %errorlevel% equ 0 goto docker_running

REM Docker is installed but not running -- try to start it
echo  [--] Docker Desktop is not running. Starting it...
if not exist "C:\Program Files\Docker\Docker\Docker Desktop.exe" goto docker_not_found
start "" "C:\Program Files\Docker\Docker\Docker Desktop.exe"
echo.
echo  ========================================
echo   NOTE: If Docker Desktop opens a window
echo   asking you to sign in, click "Skip" in
echo   the top-right corner. No account is
echo   needed for this demo.
echo  ========================================
echo.
goto wait_for_docker

:docker_not_found
echo  [!!] Could not find Docker Desktop.
echo       Please start Docker Desktop manually and try again.
echo.
pause
exit /b 1

REM Wait up to 90 seconds for Docker to respond
:wait_for_docker
set /a DOCKER_WAIT=0
:wait_docker_loop
docker version 1>NUL 2>NUL
if %errorlevel% equ 0 goto docker_running
set /a DOCKER_WAIT+=1
if %DOCKER_WAIT% geq 18 goto docker_timeout
if %DOCKER_WAIT%==1 echo   Waiting for Docker Desktop to start...
if %DOCKER_WAIT%==6 echo   Still starting...
if %DOCKER_WAIT%==12 echo   Almost there...
timeout /t 5 /nobreak 1>NUL
goto wait_docker_loop

:docker_timeout
echo  [!!] Docker Desktop did not start in time.
echo       Wait for the whale icon in your system tray
echo       to stop animating, then try again.
echo.
pause
exit /b 1

:docker_running

REM ---- Check if AI Ops Brain is already running ----
docker ps --filter "name=ai-ops-open-webui" --format "{{.Names}}" 2>NUL | findstr "ai-ops-open-webui" 1>NUL 2>NUL
if %errorlevel% neq 0 goto not_already_running

REM Local model needs no API key
findstr /C:"AIOPS_BASE_MODEL=local-llama" "%~dp0engine\.env" 1>NUL 2>NUL
if %errorlevel% equ 0 goto already_running_key_ok
REM Verify API key is valid even if already running
findstr /C:"sk-ant-" "%~dp0engine\.env" 1>NUL 2>NUL
if %errorlevel% neq 0 goto already_running_no_key
:already_running_key_ok

echo  [OK] AI Ops Brain is already running!
echo.
echo  ========================================
echo   AI Ops Brain is Ready!
echo  ========================================
echo.
echo   Your login credentials:
echo.
echo     Email:    admin@aiops.local
echo     Password: demo2026!
echo.
echo   Press any key to open AI Ops Brain
echo   in your browser...
echo  ========================================
pause 1>NUL

start http://localhost:3000

echo.
echo  ========================================
echo   Quick Links
echo  ========================================
echo.
echo     Chat:            http://localhost:3000
echo     n8n Automation:  http://localhost:5678
echo.
echo   To stop the demo, double-click
echo   "Stop AI Ops Brain.bat"
echo.
echo   You can close this window. The demo will
echo   keep running until you stop or uninstall it.
echo.
pause
exit /b 0

:already_running_no_key
echo  [OK] AI Ops Brain containers are running, but no valid API key found.
echo.
echo  ==========================================
echo   API Key Required
echo  ==========================================
echo.
echo  An Anthropic API key is needed to run AI Ops Brain.
echo  You should have received this separately.
echo  (Keys start with sk-ant-)
echo.
echo  Paste your API key below and press Enter:
echo.
set /p API_KEY="  API Key: "
if "%API_KEY%"=="" (
    echo.
    echo  [!!] No key entered. Cannot continue without an API key.
    pause
    exit /b 1
)

REM Write the key into .env
powershell -Command "(Get-Content '%~dp0engine\.env') -replace 'ANTHROPIC_API_KEY=.*', 'ANTHROPIC_API_KEY=%API_KEY%' | Set-Content '%~dp0engine\.env'"
echo.
echo  [OK] API key saved
echo.
echo  Restarting containers to apply the new key...
cd /d "%~dp0engine"
docker compose down
docker compose up -d
echo.
echo  ========================================
echo   AI Ops Brain is Ready!
echo  ========================================
echo.
echo   Your login credentials:
echo.
echo     Email:    admin@aiops.local
echo     Password: demo2026!
echo.
echo   Press any key to open AI Ops Brain
echo   in your browser...
echo  ========================================
pause 1>NUL
start http://localhost:3000
echo.
pause
exit /b 0

:not_already_running

REM Check for .env file in engine folder
if not exist "%~dp0engine\.env" goto no_env
goto env_ok

:no_env
echo  [!!] No .env file found in engine folder.
echo       The demo package may be incomplete.
echo       Please re-download the AI Ops Brain demo package.
echo.
pause
exit /b 1

:env_ok
echo  [OK] Docker is running
echo  [OK] Configuration found
echo.

REM Local model (default) needs no API key
findstr /C:"AIOPS_BASE_MODEL=local-llama" "%~dp0engine\.env" 1>NUL 2>NUL
if %errorlevel% equ 0 goto api_key_ok
REM Check if API key is present and valid (must contain sk-ant- prefix)
findstr /C:"sk-ant-" "%~dp0engine\.env" 1>NUL 2>NUL
if %errorlevel% equ 0 goto api_key_ok

echo  ==========================================
echo   API Key Required
echo  ==========================================
echo.
echo  An Anthropic API key is needed to run AI Ops Brain.
echo  You should have received this separately.
echo  (Keys start with sk-ant-)
echo.
echo  Paste your API key below and press Enter:
echo.
set /p API_KEY="  API Key: "
if "%API_KEY%"=="" (
    echo.
    echo  [!!] No key entered. Cannot continue without an API key.
    pause
    exit /b 1
)

REM Write the key into .env (replace whatever value is after ANTHROPIC_API_KEY=)
powershell -Command "(Get-Content '%~dp0engine\.env') -replace 'ANTHROPIC_API_KEY=.*', 'ANTHROPIC_API_KEY=%API_KEY%' | Set-Content '%~dp0engine\.env'"
echo.
echo  [OK] API key saved
echo.

:api_key_ok

cd /d "%~dp0engine"

REM ========================================================
REM  Load pre-packaged Docker images (offline install)
REM ========================================================
if not exist "%~dp0images" goto skip_image_load
echo  Checking for pre-packaged Docker images...
echo.

REM Check each image and load if not already present
docker image inspect ghcr.io/open-webui/open-webui:v0.8.12 1>NUL 2>NUL
if %errorlevel% equ 0 goto owui_loaded
if not exist "%~dp0images\open-webui.tar" goto owui_loaded
echo  Loading Open WebUI image...  (this may take a minute)
docker load -i "%~dp0images\open-webui.tar"
echo  [OK] Open WebUI image loaded
:owui_loaded

docker image inspect ghcr.io/berriai/litellm:v1.82.3-stable.patch.2 1>NUL 2>NUL
if %errorlevel% equ 0 goto litellm_loaded
if not exist "%~dp0images\litellm.tar" goto litellm_loaded
echo  Loading LiteLLM image...  (this may take a minute)
docker load -i "%~dp0images\litellm.tar"
echo  [OK] LiteLLM image loaded
:litellm_loaded

docker image inspect n8nio/n8n:2.13.4 1>NUL 2>NUL
if %errorlevel% equ 0 goto n8n_loaded
if not exist "%~dp0images\n8n.tar" goto n8n_loaded
echo  Loading n8n image...
docker load -i "%~dp0images\n8n.tar"
echo  [OK] n8n image loaded
:n8n_loaded

docker image inspect qdrant/qdrant:v1.17.1 1>NUL 2>NUL
if %errorlevel% equ 0 goto qdrant_loaded
if not exist "%~dp0images\qdrant.tar" goto qdrant_loaded
echo  Loading Qdrant image...
docker load -i "%~dp0images\qdrant.tar"
echo  [OK] Qdrant image loaded
:qdrant_loaded

docker image inspect mcr.microsoft.com/presidio-analyzer:2.2.362 1>NUL 2>NUL
if %errorlevel% equ 0 goto analyzer_loaded
if not exist "%~dp0images\presidio-analyzer.tar" goto analyzer_loaded
echo  Loading Presidio Analyzer image...  (this may take a minute)
docker load -i "%~dp0images\presidio-analyzer.tar"
echo  [OK] Presidio Analyzer image loaded
:analyzer_loaded

docker image inspect mcr.microsoft.com/presidio-anonymizer:2.2.362 1>NUL 2>NUL
if %errorlevel% equ 0 goto anonymizer_loaded
if not exist "%~dp0images\presidio-anonymizer.tar" goto anonymizer_loaded
echo  Loading Presidio Anonymizer image...
docker load -i "%~dp0images\presidio-anonymizer.tar"
echo  [OK] Presidio Anonymizer image loaded
:anonymizer_loaded

docker image inspect alpine:3.21 1>NUL 2>NUL
if %errorlevel% equ 0 goto alpine_loaded
if not exist "%~dp0images\alpine.tar" goto alpine_loaded
echo  Loading Alpine image...
docker load -i "%~dp0images\alpine.tar"
echo  [OK] Alpine image loaded
:alpine_loaded

echo.
echo  [OK] All Docker images ready
echo.
goto images_done

:skip_image_load
echo  [--] No images folder found. Docker will pull images from the internet.
echo       (First run downloads ~3.5 GB - this takes 15-20 minutes.)
echo.

:images_done

REM ---- Pre-seed check ----
REM Ensure volume exists
docker volume inspect ai-ops-brain-owui-data 1>NUL 2>NUL
if %errorlevel% equ 0 goto volume_exists
echo  Creating data volume...
docker volume create ai-ops-brain-owui-data 1>NUL 2>NUL
:volume_exists

REM Check if volume already has data
docker run --rm -v ai-ops-brain-owui-data:/data alpine:3.21 test -f /data/.demo-setup-complete 1>NUL 2>NUL
if %errorlevel% equ 0 goto seed_exists

REM Volume is empty -- check for seed file
if not exist "owui-seed.tar" goto no_seed

REM Load seed data into volume
echo  First run detected -- loading pre-built demo data...
docker run --rm -v ai-ops-brain-owui-data:/data -v "%CD%/owui-seed.tar":/seed.tar:ro alpine:3.21 sh -c "tar xf /seed.tar -C /data"
if %errorlevel% neq 0 goto seed_failed
echo  [OK] Demo data loaded
goto seed_done

:seed_exists
echo  [OK] Existing demo data found
goto seed_done

:no_seed
echo  [--] No seed data found. Will run full API setup.
goto seed_done

:seed_failed
echo  [!!] Seed load failed. Will fall back to API setup.
goto seed_done

:seed_done
echo.

REM ---- Start containers ----
echo  Starting containers...
echo.

docker compose up -d

if %errorlevel% neq 0 goto compose_failed
goto compose_ok

:compose_failed
echo.
echo  [!!] Failed to start containers. Check the error above.
pause
exit /b 1

:compose_ok
echo.
echo  ========================================
echo   AI Ops Brain is starting up!
echo  ========================================
echo.
echo   Waiting for services to initialize...
echo   (This usually takes 1-3 minutes)
echo.

REM Wait for the Open WebUI container to be ready
set /a WAIT_COUNT=0
:wait_container
docker exec ai-ops-open-webui echo ready 1>NUL 2>NUL
if %errorlevel% equ 0 goto container_ready
set /a WAIT_COUNT+=1
if %WAIT_COUNT% geq 60 goto container_timeout
if %WAIT_COUNT%==1 echo   Waiting for LiteLLM healthcheck...
if %WAIT_COUNT%==6 echo   LiteLLM starting up...
if %WAIT_COUNT%==12 echo   Starting Open WebUI...
if %WAIT_COUNT%==24 echo   Loading models...
if %WAIT_COUNT%==36 echo   Almost there...
if %WAIT_COUNT%==48 echo   Still working...
timeout /t 5 /nobreak 1>NUL
goto wait_container

:container_timeout
echo.
echo  [!!] Timed out waiting for containers to start.
echo       Run "docker compose logs" in the engine folder for details.
echo.
pause
exit /b 1

:container_ready
echo  [OK] All containers running
echo.

REM Run auto-setup
echo  Running demo setup...
echo.
docker exec ai-ops-open-webui python /app/setup-demo.py

if %errorlevel% neq 0 goto setup_failed
goto setup_ok

:setup_failed
echo.
echo  [!!] Setup encountered errors. Check output above.
echo       You can re-run this bat file to retry.
echo.
pause
exit /b 1

:setup_ok
echo.
echo  ========================================
echo   AI Ops Brain is Ready!
echo  ========================================
echo.
echo   Your login credentials:
echo.
echo     Email:    admin@aiops.local
echo     Password: demo2026!
echo.
echo   Press any key to open AI Ops Brain
echo   in your browser...
echo  ========================================
pause 1>NUL

start http://localhost:3000

echo.
echo  ========================================
echo   Quick Links
echo  ========================================
echo.
echo     Chat:            http://localhost:3000
echo     n8n Automation:  http://localhost:5678
echo.
echo   To remove the demo, double-click
echo   "Uninstall AI Ops Brain.bat"
echo.
echo   You can close this window. The demo will
echo   keep running until you uninstall it.
echo.
pause
