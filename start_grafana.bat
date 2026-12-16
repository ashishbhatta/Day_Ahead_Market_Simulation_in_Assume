@echo off
rem ===========================================================================
rem  OPTIONAL: starts Grafana (charts in the browser) and its database with Docker.
rem  The simulations and analyses also work without it.
rem   1. Docker Desktop missing?  offers to install it (asks first)
rem   2. starts Docker Desktop if needed
rem   3. starts the database and Grafana (first time: downloads them, some minutes)
rem  Afterwards run run_dmas_simulations.bat: the results appear in Grafana.
rem ===========================================================================
setlocal
cd /d "%~dp0"
if not defined IEX_GRAFANA_PORT set "IEX_GRAFANA_PORT=3000"
if not defined IEX_DB_PORT set "IEX_DB_PORT=5432"

echo.
echo [1/3] Looking for Docker...
where docker >nul 2>nul
if not errorlevel 1 goto :have_docker
if exist "%ProgramFiles%\Docker\Docker\resources\bin\docker.exe" (
    set "PATH=%PATH%;%ProgramFiles%\Docker\Docker\resources\bin"
    goto :have_docker
)
echo       Docker Desktop is not installed. Grafana needs it (about 3 GB of disk space with the
echo       downloads, 8 GB of memory recommended). It is free for personal use, education and
echo       small companies; see https://www.docker.com/legal/docker-subscription-service-agreement
echo.
where winget >nul 2>nul
if errorlevel 1 (
    echo       Please install it from https://www.docker.com/products/docker-desktop/
    echo       then restart the computer and run start_grafana.bat again.
    goto :fail
)
choice /c YN /m "Install Docker Desktop now"
if errorlevel 2 goto :fail
winget install --exact --id Docker.DockerDesktop
if errorlevel 1 (
    echo ERROR: The installation failed. Install Docker Desktop from https://www.docker.com/products/docker-desktop/
    goto :fail
)
echo.
echo  Docker Desktop is installed. RESTART THE COMPUTER, open Docker Desktop once and accept its
echo  terms, then run start_grafana.bat again.
pause
exit /b 0

:have_docker
echo.
echo [2/3] Checking that Docker is running...
docker info >nul 2>nul
if not errorlevel 1 goto :docker_up
echo       Starting Docker Desktop (up to 3 minutes)...
if exist "%ProgramFiles%\Docker\Docker\Docker Desktop.exe" start "" "%ProgramFiles%\Docker\Docker\Docker Desktop.exe"
set /a TRIES=0
:wait
ping -n 6 127.0.0.1 >nul
docker info >nul 2>nul
if not errorlevel 1 goto :docker_up
set /a TRIES+=1
if %TRIES% lss 36 goto :wait
echo ERROR: Docker does not respond. Open Docker Desktop, wait until it says it is running, then try again.
goto :fail

:docker_up
echo.
echo [3/3] Starting the database and Grafana...
if not "%IEX_DB_PORT%"=="5432" goto :compose
docker container inspect -f "{{.State.Running}}" assume_db 2>nul | findstr "true" >nul
if errorlevel 1 goto :compose
docker container inspect -f "{{.State.Running}}" assume_grafana 2>nul | findstr "true" >nul
if errorlevel 1 goto :compose
echo       The Grafana of an ASSUME installation is already running: using that one.
goto :ready

:compose
docker compose -f grafana\docker-compose.yml up -d --wait
if errorlevel 1 (
    echo.
    echo ERROR: Grafana did not start. See the message above.
    echo  "port is already allocated": another program uses port %IEX_DB_PORT% or %IEX_GRAFANA_PORT%. Choose other ports, e.g.
    echo      set IEX_DB_PORT=5433
    echo      set IEX_GRAFANA_PORT=3001
    echo  in a command prompt, and start start_grafana.bat and run_dmas_simulations.bat from that same window.
    goto :fail
)

:ready
echo.
echo ===========================================================================
echo  Grafana is running: http://localhost:%IEX_GRAFANA_PORT%   (login, only to edit: assume / assume)
echo  Now run run_dmas_simulations.bat; its results appear in Grafana.
echo  stop_grafana.bat stops it again (stored results are kept).
echo ===========================================================================
if not defined IEX_NO_BROWSER start "" "http://localhost:%IEX_GRAFANA_PORT%"
pause
exit /b 0

:fail
echo.
echo Grafana was not started. The simulations also work without it.
pause
exit /b 1
