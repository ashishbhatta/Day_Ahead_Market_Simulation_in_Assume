@echo off
title MCV Error Metrics
rem Runs mcv_error_metrics.py with the project environment (create it once with setup_env.bat).
cd /d "%~dp0"
call "%~dp0..\..\tools\activate_env.bat" || (pause & exit /b 1)
python mcv_error_metrics.py %*
echo.
echo Script execution finished.
pause
