@echo off
rem ===========================================================================
rem  Runs all offline example scripts of the project in order:
rem    A. data preparation (availability factors, demand units)
rem    B. post-processing of the bundled ASSUME results (04_simulation_outputs)
rem    C. analysis scripts of the paper (05_analysis)
rem  No internet connection is needed. Run setup_env.bat once before.
rem  The market simulations themselves are re-run with run_market_simulations.bat.
rem ===========================================================================
setlocal
cd /d "%~dp0"
call "%~dp0tools\activate_env.bat" || (pause & exit /b 1)
set "MPLBACKEND=Agg"
set /a N=0
set /a FAILED=0
set "FAILED_LIST="

rem ---------------- A. data preparation ----------------
call :run "CEA reports to daily wind generation" "01_raw_data\CEA_daily_generation_reports\wind_data_extract.py"
call :run "CEA reports to daily biomass generation" "01_raw_data\CEA_daily_generation_reports\Bagess_data_extract.py"
call :run "Hydro availability factor (15 min)" "02_processed_data\availability_factor_preparation\hydro\availability_factor_hydropower.py"
call :run "Solar availability factor (15 min)" "02_processed_data\availability_factor_preparation\solar\solar_availability_factor.py"
call :run "Wind and biomass availability factor, January 2026" "02_processed_data\availability_factor_preparation\wind and biomass\Availabity_factor_wind_biomass.py"
call :run "IEX aggregate demand to 10 demand units" "02_processed_data\demand_units\demand_units_extractor.py" --no-plot

rem ---------------- B. simulation post-processing ----------------
call :run "Validate the simulation runs (results_summary)" "03_simulation_runs\New_simulation\validate_results.py"
call :run "Arbitrage with actual IEX prices (price-taker)" "03_simulation_runs\New_simulation\actual_price_arbitrage.py"
call :run "Reserve availability hours" "03_simulation_runs\New_simulation\reserve_hours.py"
call :run "Paper result figures" "03_simulation_runs\New_simulation\plot_figures.py"
for %%C in (jan_psh jan_bess jun_psh jun_bess) do call :run "Market-order summary iex2026_%%C" "04_simulation_outputs\iex2026_%%C_iex_dam\market_order_analysis.py"

rem ---------------- C. analysis (05_analysis) ----------------
call :run "MCP error metrics (MAE, RMSE, r)" "05_analysis\mcp_error_metrics\mcp_error_metrics.py"
call :run "MCV error metrics" "05_analysis\mcv_error_metrics\mcv_error_metrics.py"
for /d %%D in ("05_analysis\mean daily peak*") do call :run "Mean daily peak-trough price spread" "%%D\Mean-price_spread.py"
call :run "Price duration curves" "05_analysis\Price_duration plot _and_analysis\price_duration_analysis.py"
call :run "Market-order analysis (365 days)" "05_analysis\market order analysis (uses 365 days)\market_order_analysis.py"
set "M=05_analysis\Monthly charged and discharged energy, revenue, average prices, and equivalent full cycles"
call :run "Monthly storage metrics" "%M%\monthly_storage_metrics.py"
call :run "Annual earning and discharge" "%M%\annual_storage_metrics.py"
call :run "Calculation workbook (Excel)" "%M%\make_calculation_excel.py"
call :run "Revenue: simulated market vs actual IEX prices" "05_analysis\storage revenue compartion actual and simulated\actual_vs_simulated_revenue.py"
call :run "Reserve availability and potential revenue" "05_analysis\Reserve availability and potential calculations\reserve_availability.py"

echo.
echo ===========================================================================
if %FAILED%==0 (
    echo  All %N% example scripts finished without errors.
) else (
    echo  %FAILED% of %N% scripts failed:%FAILED_LIST%   ^(scroll up for the messages^)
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
