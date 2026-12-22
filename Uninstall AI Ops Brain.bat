@echo off
setlocal
title AI Ops Brain - Uninstall
echo.
echo  ========================================
echo   AI Ops Brain - Uninstall
echo  ========================================
echo.
echo  This tool will remove the AI Ops Brain demo
echo  from your computer.
echo.
echo  What will be removed:
echo    - AI Ops Brain containers (chat, AI, automation)
echo    - Demo data (chat history, uploaded files)
echo    - Docker images downloaded for this demo
echo.
echo  What will NOT be removed:
echo    - Docker Desktop (you'll be asked separately)
echo    - Any other Docker projects on this computer
echo    - This folder (you can delete it manually)
echo.
echo  ----------------------------------------
echo.

REM ---- Step 1: Confirm uninstall ----
:ask_uninstall
set "CONFIRM="
set /p "CONFIRM=  Do you want to remove the AI Ops Brain demo? (Y/N): "
if /i "%CONFIRM%"=="Y" goto do_uninstall
if /i "%CONFIRM%"=="N" goto cancelled
echo.
echo  Please type Y or N and press Enter.
echo.
goto ask_uninstall

:cancelled
echo.
echo  Cancelled. Nothing was changed.
echo.
pause
exit /b 0

:do_uninstall
echo.

REM ---- Step 2: Check if Docker is available ----
where docker 1>NUL 2>NUL
if %errorlevel% neq 0 goto no_docker

REM Make sure Docker is running
docker version 1>NUL 2>NUL
if %errorlevel% equ 0 goto docker_ready

echo  [--] Docker Desktop is not running. Starting it...
if exist "C:\Program Files\Docker\Docker\Docker Desktop.exe" (
    start "" "C:\Program Files\Docker\Docker\Docker Desktop.exe"
)

set /a DW=0
:docker_wait_loop
docker version 1>NUL 2>NUL
if %errorlevel% equ 0 goto docker_ready
set /a DW+=1
if %DW% geq 18 goto docker_start_failed
if %DW%==1 echo   Waiting for Docker to start...
timeout /t 5 /nobreak 1>NUL
goto docker_wait_loop

:docker_start_failed
echo  [!!] Docker did not start. Some cleanup may be incomplete.
echo       You can uninstall Docker Desktop from
echo       Settings ^> Apps ^> Docker Desktop
echo.
pause
exit /b 1

:docker_ready
echo  ----------------------------------------
echo   Step 1 of 3: Stopping containers...
echo  ----------------------------------------
echo.

cd /d "%~dp0engine"
docker compose down 2>NUL
echo.
echo  [OK] Containers stopped
echo.

echo  ----------------------------------------
echo   Step 2 of 3: Removing demo data...
echo  ----------------------------------------
echo.

REM Remove the external volume
docker volume rm ai-ops-brain-owui-data 2>NUL
echo  [OK] Demo data removed
echo.

echo  ----------------------------------------
echo   Step 3 of 3: Removing Docker images...
echo  ----------------------------------------
echo.

docker rmi ghcr.io/open-webui/open-webui:v0.8.12 2>NUL
docker rmi ghcr.io/berriai/litellm:v1.82.3-stable.patch.2 2>NUL
docker rmi n8nio/n8n:2.13.4 2>NUL
docker rmi qdrant/qdrant:v1.17.1 2>NUL
docker rmi mcr.microsoft.com/presidio-analyzer:2.2.362 2>NUL
docker rmi mcr.microsoft.com/presidio-anonymizer:2.2.362 2>NUL
docker rmi alpine:3.21 2>NUL

echo  [OK] Docker images removed
echo.
echo  ========================================
echo   AI Ops Brain demo has been removed!
echo  ========================================
echo.
goto ask_docker_uninstall

:no_docker
echo  [--] Docker is not installed. Nothing to clean up.
echo.
echo  [OK] AI Ops Brain demo removal complete.
echo.
echo  You can delete this folder to finish cleanup.
echo.
pause
exit /b 0

REM ========================================================
REM  Optional: Remove Docker Desktop
REM ========================================================
:ask_docker_uninstall
echo  ----------------------------------------
echo.
echo  Docker Desktop is still installed on this PC.
echo.
echo  If you don't use Docker for anything else,
echo  you can remove it now to fully clean up.
echo.
echo  NOTE: This will remove Docker Desktop entirely.
echo  If you use Docker for other projects, select N.
echo.
:ask_docker
set "DKCONFIRM="
set /p "DKCONFIRM=  Remove Docker Desktop? (Y/N): "
if /i "%DKCONFIRM%"=="Y" goto remove_docker
if /i "%DKCONFIRM%"=="N" goto keep_docker
echo.
echo  Please type Y or N and press Enter.
echo.
goto ask_docker

:remove_docker
echo.
echo  Removing Docker Desktop...
echo  (This may take a minute)
echo.

REM Try winget first
winget uninstall Docker.DockerDesktop --silent 1>NUL 2>NUL
if %errorlevel% equ 0 goto docker_removed

REM Fallback: try the Docker uninstaller directly
if exist "C:\Program Files\Docker\Docker\Docker Desktop Installer.exe" (
    "C:\Program Files\Docker\Docker\Docker Desktop Installer.exe" uninstall --quiet
    if %errorlevel% equ 0 goto docker_removed
)

echo  [--] Automatic removal did not complete.
echo       You can uninstall Docker Desktop manually:
echo       Settings ^> Apps ^> Docker Desktop
echo.
goto final_message

:docker_removed
echo  [OK] Docker Desktop has been removed.
echo       You may need to restart your computer.
echo.
goto final_message

:keep_docker
echo.
echo  [OK] Docker Desktop was kept installed.
echo.
goto final_message

:final_message
echo  ========================================
echo   Cleanup Complete!
echo  ========================================
echo.
echo  You can now delete this folder to remove
echo  all remaining demo files.
echo.
echo  Thank you for trying AI Ops Brain!
echo.
pause
