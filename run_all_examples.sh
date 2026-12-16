#!/usr/bin/env bash
# ===========================================================================
#  Runs all offline example scripts of the project in order (macOS / Linux):
#    A. data preparation (availability factors, demand units)
#    B. post-processing of the bundled ASSUME results (04_simulation_outputs)
#    C. analysis scripts of the paper (05_analysis)
#  No internet connection is needed. Run ./setup_env.sh once before.
#  The market simulations themselves are re-run with ./run_market_simulations.sh.
# ===========================================================================
cd "$(dirname "$0")"
. tools/activate_env.sh || exit 1
export MPLBACKEND=Agg

N=0; FAILED=0; FAILED_LIST=""
run() {   # $1 = label, $2 = script (relative to the project folder), $3... = arguments
    local label="$1"; shift
    N=$((N + 1))
    echo
    echo "---------------------------------------------------------------------------"
    echo " [$N] $label"
    echo "---------------------------------------------------------------------------"
    if ! python "$@"; then
        FAILED=$((FAILED + 1)); FAILED_LIST="$FAILED_LIST [$N]"
        echo " >> FAILED: $label"
    fi
}

# ---------------- A. data preparation ----------------
run "CEA reports to daily wind generation" "01_raw_data/CEA_daily_generation_reports/wind_data_extract.py"
run "CEA reports to daily biomass generation" "01_raw_data/CEA_daily_generation_reports/Bagess_data_extract.py"
run "Hydro availability factor (15 min)" "02_processed_data/availability_factors/hydro/availability_factor_hydropower.py"
run "Solar availability factor (15 min)" "02_processed_data/availability_factors/solar/solar_availability_factor.py"
run "Wind and biomass availability factor, January 2026" "02_processed_data/availability_factors/wind and biomass/Availabity_factor_wind_biomass.py"
run "IEX aggregate demand to 10 demand units" "02_processed_data/demand_units/demand_units_extractor.py" --no-plot

# ---------------- B. simulation post-processing ----------------
run "Validate the simulation runs (results_summary)" "03_simulation_runs/Heuristic_simulation/validate_results.py"
run "Arbitrage with actual IEX prices (price-taker)" "03_simulation_runs/Heuristic_simulation/actual_price_arbitrage.py"
run "Reserve availability hours" "03_simulation_runs/Heuristic_simulation/reserve_hours.py"
run "Paper result figures" "03_simulation_runs/Heuristic_simulation/plot_figures.py"
for c in jan_psh jan_bess jun_psh jun_bess; do
    run "Market-order summary iex2026_$c" "04_simulation_outputs/iex2026_${c}_iex_dam/market_order_analysis.py"
done

# ---------------- C. analysis (05_analysis) ----------------
run "MCP error metrics (MAE, RMSE, r)" "05_analysis/mcp_error_metrics/mcp_error_metrics.py"
run "MCV error metrics" "05_analysis/mcv_error_metrics/mcv_error_metrics.py"
for d in "05_analysis/mean daily peak"*; do
    run "Mean daily peak-trough price spread" "$d/Mean-price_spread.py"
done
run "Price duration curves" "05_analysis/Price_duration plot _and_analysis/price_duration_analysis.py"
run "Market-order analysis (365 days)" "05_analysis/market order analysis (uses 365 days)/market_order_analysis.py"
M="05_analysis/monthly_annual_storage_metrics"
run "Monthly storage metrics" "$M/monthly_storage_metrics.py"
run "Annual earning and discharge" "$M/annual_storage_metrics.py"
run "Calculation workbook (Excel)" "$M/make_calculation_excel.py"
run "Revenue: simulated market vs actual IEX prices" "05_analysis/storage revenue compartion actual and simulated/actual_vs_simulated_revenue.py"
run "Reserve availability and potential revenue" "05_analysis/Reserve availability and potential calculations/reserve_availability.py"

echo
echo "==========================================================================="
if [ "$FAILED" -eq 0 ]; then
    echo " All $N example scripts finished without errors."
else
    echo " $FAILED of $N scripts failed:$FAILED_LIST   (scroll up for the messages)"
fi
echo "==========================================================================="
exit "$FAILED"
