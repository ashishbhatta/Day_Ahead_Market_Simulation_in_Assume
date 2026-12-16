@echo off
rem ===========================================================================
rem  PSH and BESS with the DMAS (optimisation-based) bidding agent, January and June
rem  (about 5-10 min). Not part of the paper's results: they are written to
rem  04_simulation_outputs\dmas. Run setup_env.bat once before.
rem  Optional: start start_grafana.bat first to see the results in Grafana, or add an option:
rem     run_dmas_simulations.bat --db csv ^| local_db ^| timescale
rem ===========================================================================
setlocal
cd /d "%~dp0"
call "%~dp0tools\activate_env.bat" || (pause & exit /b 1)
set /a N=0
set /a FAILED=0
set "FAILED_LIST="
set "S=03_simulation_runs\DMAS_simulation"
set "OPTIONS=%*"

for %%C in (jan_psh jan_bess jun_psh jun_bess) do call :run "DMAS storage case iex2026_%%C" "%S%\run_simulations.py" iex2026_%%C %OPTIONS%
call :run "Validate the runs (results_summary)" "%S%\validate_results.py"

echo.
echo ===========================================================================
if %FAILED%==0 (
    echo  All %N% steps finished without errors. Results: 04_simulation_outputs\dmas\results_summary.md
) else (
    echo  %FAILED% of %N% steps failed:%FAILED_LIST%   ^(scroll up for the messages^)
)
echo ===========================================================================
pause
exit /b %FAILED%

:run
rem  %1 = label, %2 = script (relative to the project folder), %3... = arguments
set /a N+=1
echo.
echo ---------------------------------------------------------------------------
echo  [%N%] %~1
echo ---------------------------------------------------------------------------
python %2 %3 %4 %5 %6 %7 %8 %9
if errorlevel 1 (
    set /a FAILED+=1
    set "FAILED_LIST=%FAILED_LIST% [%N%]"
    echo  ^>^> FAILED: %~1
)
exit /b 0
