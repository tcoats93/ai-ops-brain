@echo off
setlocal
title AI Ops Brain - Stopping...
echo.
echo  ========================================
echo   AI Ops Brain - Stop
echo  ========================================
echo.

REM Check if Docker is available
where docker 1>NUL 2>NUL
if %errorlevel% neq 0 goto no_docker

REM Check if Docker is running
docker version 1>NUL 2>NUL
if %errorlevel% neq 0 goto docker_not_running

REM Check if any AI Ops containers are running
docker ps --filter "name=ai-ops" --format "{{.Names}}" 2>NUL | findstr "ai-ops" 1>NUL 2>NUL
if %errorlevel% neq 0 goto not_running

echo  Stopping AI Ops Brain containers...
echo.

cd /d "%~dp0engine"
docker compose down

if %errorlevel% neq 0 goto stop_failed

echo.
echo  ========================================
echo   AI Ops Brain has been stopped.
echo  ========================================
echo.
echo   Your demo data is preserved. To start
echo   again, double-click "Start AI Ops Brain.bat"
echo.
echo   To fully remove the demo from your PC,
echo   run "Uninstall AI Ops Brain.bat" instead.
echo.
pause
exit /b 0

:not_running
echo  AI Ops Brain is not currently running.
echo  Nothing to stop.
echo.
pause
exit /b 0

:docker_not_running
echo  [--] Docker Desktop is not running.
echo       AI Ops Brain containers are not active.
echo.
pause
exit /b 0

:no_docker
echo  [--] Docker is not installed.
echo       AI Ops Brain is not running.
echo.
pause
exit /b 0

:stop_failed
echo.
echo  [!!] Failed to stop containers. Check the error above.
echo       You can also stop them from Docker Desktop.
echo.
pause
exit /b 1
