#!/usr/bin/env bash
# ===========================================================================
#  Re-runs the ASSUME day-ahead market simulations of the paper (about 15-25 min):
#    1. January and June markets without storage
#    2. price forecasts for the storage plants (simulated no-storage MCP)
#    3. PSH and BESS in January and June (one run per process, keeps memory low)
#    4. validation, figures, and the thermal-availability sensitivity (x0.8 / x1.2)
#  Results are written to 04_simulation_outputs (the bundled results are replaced by
#  the re-run, which gives the same numbers). Run ./setup_env.sh once before.
#  If Grafana is running (./start_grafana.sh, optional), the results are also stored there.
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

S="03_simulation_runs/Heuristic_simulation"
run "Market without storage, January" "$S/run_simulations.py" iex2026_jan_nostorage
run "Market without storage, June" "$S/run_simulations.py" iex2026_jun_nostorage
run "Price forecasts for the storage plants" "$S/make_forecasts.py"
for c in jan_psh jan_bess jun_psh jun_bess; do
    run "Storage case iex2026_$c" "$S/run_simulations.py" "iex2026_$c"
done
run "Validate the runs (results_summary)" "$S/validate_results.py"
run "Paper result figures" "$S/plot_figures.py"
run "Thermal availability sensitivity, June (x0.8 / x1.0 / x1.2)" "05_analysis/thermal_sensitivity/thermal_sensitivity.py"

echo
echo "==========================================================================="
if [ "$FAILED" -eq 0 ]; then
    echo " All $N steps finished without errors. Now run ./run_all_examples.sh for the analysis."
else
    echo " $FAILED of $N steps failed:$FAILED_LIST   (scroll up for the messages)"
fi
echo "==========================================================================="
exit "$FAILED"
