@echo off
title Price Duration Analysis
rem Runs price_duration_analysis.py with the project environment (create it once with setup_env.bat).
cd /d "%~dp0"
call "%~dp0..\..\tools\activate_env.bat" || (pause & exit /b 1)
python price_duration_analysis.py %*
echo.
echo Script execution finished.
pause
