@echo off
rem ===========================================================================
rem  Re-runs the ASSUME day-ahead market simulations of the paper (about 15-25 min):
rem    1. January and June markets without storage
rem    2. price forecasts for the storage plants (simulated no-storage MCP)
rem    3. PSH and BESS in January and June (one run per process, keeps memory low)
rem    4. validation, figures, and the thermal-availability sensitivity (x0.8 / x1.2)
rem  Results are written to 04_simulation_outputs (the bundled results are replaced by
rem  the re-run, which gives the same numbers). Run setup_env.bat once before.
rem  If Grafana is running (start_grafana.bat, optional), the results are also stored there.
rem ===========================================================================
setlocal
cd /d "%~dp0"
call "%~dp0tools\activate_env.bat" || (pause & exit /b 1)
set "MPLBACKEND=Agg"
set /a N=0
set /a FAILED=0
set "FAILED_LIST="
set "S=03_simulation_runs\Heuristic_simulation"

call :run "Market without storage, January" "%S%\run_simulations.py" iex2026_jan_nostorage
call :run "Market without storage, June" "%S%\run_simulations.py" iex2026_jun_nostorage
call :run "Price forecasts for the storage plants" "%S%\make_forecasts.py"
for %%C in (jan_psh jan_bess jun_psh jun_bess) do call :run "Storage case iex2026_%%C" "%S%\run_simulations.py" iex2026_%%C
call :run "Validate the runs (results_summary)" "%S%\validate_results.py"
call :run "Paper result figures" "%S%\plot_figures.py"
call :run "Thermal availability sensitivity, June (x0.8 / x1.0 / x1.2)" "05_analysis\thermal_sensitivity\thermal_sensitivity.py"

echo.
echo ===========================================================================
if %FAILED%==0 (
    echo  All %N% steps finished without errors. Now run run_all_examples.bat for the analysis.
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
