#!/usr/bin/env bash
# ===========================================================================
#  PSH and BESS with the DMAS (optimisation-based) bidding agent, January and June
#  (about 5-10 min). Not part of the paper's results: they are written to
#  04_simulation_outputs/dmas. Run ./setup_env.sh once before.
#  Optional: run ./start_grafana.sh first to see the results in Grafana, or add an option:
#     ./run_dmas_simulations.sh --db csv | local_db | timescale
# ===========================================================================
cd "$(dirname "$0")"
. tools/activate_env.sh || exit 1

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

S="03_simulation_runs/DMAS_simulation"
for c in jan_psh jan_bess jun_psh jun_bess; do
    run "DMAS storage case iex2026_$c" "$S/run_simulations.py" "iex2026_$c" "$@"
done
run "Validate the runs (results_summary)" "$S/validate_results.py"

echo
echo "==========================================================================="
if [ "$FAILED" -eq 0 ]; then
    echo " All $N steps finished without errors. Results: 04_simulation_outputs/dmas/results_summary.md"
else
    echo " $FAILED of $N steps failed:$FAILED_LIST   (scroll up for the messages)"
fi
echo "==========================================================================="
exit "$FAILED"
