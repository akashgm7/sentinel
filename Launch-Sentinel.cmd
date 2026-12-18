@echo off
setlocal
cd /d "%~dp0"
if not exist "start.ps1" (
  echo Extract the entire ZIP first and open the sentinel folder.
  pause
  exit /b 1
)
docker info >nul 2>&1
if errorlevel 1 (
  echo Start Docker Desktop with Linux containers. Wait for the engine to run and try again.
  pause
  exit /b 1
)
echo Starting Sentinel. The first build can take several minutes.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0start.ps1"
if errorlevel 1 (
  echo Startup failed. Check the error above and the container status below.
  docker compose ps -a
  pause
  exit /b 1
)
start "" "http://127.0.0.1:8000/"
