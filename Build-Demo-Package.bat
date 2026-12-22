@echo off
setlocal
title AI Ops Brain - Build Offline Package

REM Set working directory to where this bat file lives
cd /d "%~dp0"
echo  Working directory: %CD%
echo.

echo  ========================================
echo   AI Ops Brain - Build Offline Package
echo  ========================================
echo.

REM ---- Verify Docker is running ----
echo  Checking Docker...
docker version 1>NUL 2>NUL
if %errorlevel% neq 0 (
    echo  [!!] Docker is not running. Start Docker Desktop first.
    goto done
)
echo  [OK] Docker is running
echo.

REM ---- Verify all images exist ----
echo  Checking required Docker images...

set "MISSING=0"

docker image inspect ghcr.io/open-webui/open-webui:v0.8.12 1>NUL 2>NUL
if %errorlevel% neq 0 (
    echo  [!!] Missing: ghcr.io/open-webui/open-webui:v0.8.12
    set "MISSING=1"
) else (
    echo  [OK] open-webui:v0.8.12
)

docker image inspect ghcr.io/berriai/litellm:v1.82.3-stable.patch.2 1>NUL 2>NUL
if %errorlevel% neq 0 (
    echo  [!!] Missing: ghcr.io/berriai/litellm:v1.82.3-stable.patch.2
    set "MISSING=1"
) else (
    echo  [OK] litellm:v1.82.3-stable.patch.2
)

docker image inspect n8nio/n8n:2.13.4 1>NUL 2>NUL
if %errorlevel% neq 0 (
    echo  [!!] Missing: n8nio/n8n:2.13.4
    set "MISSING=1"
) else (
    echo  [OK] n8n:2.13.4
)

docker image inspect qdrant/qdrant:v1.17.1 1>NUL 2>NUL
if %errorlevel% neq 0 (
    echo  [!!] Missing: qdrant/qdrant:v1.17.1
    set "MISSING=1"
) else (
    echo  [OK] qdrant:v1.17.1
)

if "%MISSING%"=="1" (
    echo.
    echo  [!!] Some images are missing. Pull them first.
    goto done
)

echo.

REM ---- Check for Docker Desktop installer ----
if not exist "demo-package\installers" mkdir "demo-package\installers"

if exist "demo-package\installers\DockerDesktopInstaller.exe" (
    echo  [OK] Docker Desktop installer found
) else (
    echo  [!!] Docker Desktop installer not found.
    echo       Expected: demo-package\installers\DockerDesktopInstaller.exe
    goto done
)

REM ---- Pull alpine:3.21 for seed loading ----
docker image inspect alpine:3.21 1>NUL 2>NUL
if %errorlevel% neq 0 (
    echo  Pulling alpine:3.21 image...
    docker pull alpine:3.21
) else (
    echo  [OK] alpine:3.21
)

echo.
echo  ----------------------------------------
echo   Exporting Docker images
echo   (This takes 5-10 minutes)
echo  ----------------------------------------
echo.

REM ---- Use a temp folder to avoid OneDrive issues ----
set "TMPIMG=%TEMP%\ai-ops-build-images"
if not exist "%TMPIMG%" mkdir "%TMPIMG%"
echo  Saving to temp folder: %TMPIMG%
echo.

echo  [1/5] Saving Open WebUI...  (largest, ~2 GB)
docker save ghcr.io/open-webui/open-webui:v0.8.12 -o "%TMPIMG%\open-webui.tar"
if %errorlevel% neq 0 (
    echo  [!!] FAILED to save Open WebUI
    goto done
)
echo  [OK] Open WebUI saved

echo  [2/5] Saving LiteLLM...
docker save ghcr.io/berriai/litellm:v1.82.3-stable.patch.2 -o "%TMPIMG%\litellm.tar"
if %errorlevel% neq 0 (
    echo  [!!] FAILED to save LiteLLM
    goto done
)
echo  [OK] LiteLLM saved

echo  [3/5] Saving n8n...
docker save n8nio/n8n:2.13.4 -o "%TMPIMG%\n8n.tar"
if %errorlevel% neq 0 (
    echo  [!!] FAILED to save n8n
    goto done
)
echo  [OK] n8n saved

echo  [4/5] Saving Qdrant...
docker save qdrant/qdrant:v1.17.1 -o "%TMPIMG%\qdrant.tar"
if %errorlevel% neq 0 (
    echo  [!!] FAILED to save Qdrant
    goto done
)
echo  [OK] Qdrant saved

echo  [5/5] Saving Alpine...
docker save alpine:3.21 -o "%TMPIMG%\alpine.tar"
if %errorlevel% neq 0 (
    echo  [!!] FAILED to save Alpine
    goto done
)
echo  [OK] Alpine saved

echo.
echo  All images exported. Moving to demo-package...
echo.

REM ---- Move from temp to demo-package ----
if not exist "demo-package\images" mkdir "demo-package\images"

move /Y "%TMPIMG%\open-webui.tar" "demo-package\images\open-webui.tar"
move /Y "%TMPIMG%\litellm.tar" "demo-package\images\litellm.tar"
move /Y "%TMPIMG%\n8n.tar" "demo-package\images\n8n.tar"
move /Y "%TMPIMG%\qdrant.tar" "demo-package\images\qdrant.tar"
move /Y "%TMPIMG%\alpine.tar" "demo-package\images\alpine.tar"

rmdir /q "%TMPIMG%" 2>NUL

echo.
echo  ========================================
echo   Package Ready!
echo  ========================================
echo.
echo  demo-package\ now contains everything
echo  for a fully offline demo.
echo.
echo  Next step: Zip demo-package\ and share.
echo  Total size: approximately 4-5 GB.
echo.

:done
echo.
echo  Press any key to close...
pause 1>NUL
