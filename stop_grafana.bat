@echo off
rem  Stops the Grafana and database containers of this project. Stored results are kept.
setlocal
cd /d "%~dp0"
docker compose -f grafana\docker-compose.yml down
if errorlevel 1 echo Docker is not running, so there is nothing to stop.
pause
