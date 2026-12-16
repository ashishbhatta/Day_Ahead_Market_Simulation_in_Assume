# IEX DAM storage with the DMAS bidding agent (added 2026-12-16)

PSH and BESS in January and June 2026, as in `../Heuristic_simulation`, but bidding with a DMAS
(optimisation-based) storage agent instead of the paper's heuristic rule. Fleet, demand, price
forecast, market and storage parameters are identical. **These are not the paper's results**; they are
kept in `04_simulation_outputs\dmas`, separate from the paper's results.

## Run
One click: `run_dmas_simulations.bat` in the project folder (macOS / Linux: `bash run_dmas_simulations.sh`),
about 5-10 min for all cases. Run `setup_env.bat` once before; it creates the environment `iex_analysis`.

Single cases:
```
conda activate iex_analysis
set PYTHONNOUSERSITE=1
cd /d "<project folder>\03_simulation_runs\DMAS_simulation"
python run_simulations.py iex2026_jan_psh
python validate_results.py
```
Other cases: `iex2026_jan_bess`, `iex2026_jun_psh`, `iex2026_jun_bess`. (`PYTHONNOUSERSITE` makes Python ignore another
ASSUME version that may be installed on the computer; the one-click scripts set it themselves.)

## Results: CSV, local database or Grafana
CSV files are always written to `04_simulation_outputs\dmas\<case>_dmas\`, the tables to
`04_simulation_outputs\dmas\results_summary.md` and `04_simulation_outputs\agent_comparison.csv`.

| Option | Stores | Needs |
|---|---|---|
| `--db auto` (default) | CSV, and the Grafana database if it is running | nothing |
| `--db csv` | CSV only | nothing |
| `--db local_db` | CSV and one SQLite file, `04_simulation_outputs\local_db\assume_db.db` | nothing |
| `--db timescale` | CSV and the Grafana database; stops if it is not running | `start_grafana.bat` |

The option also works with the one-click file: `run_dmas_simulations.bat --db local_db`. Grafana set-up: `grafana\README.md`.

## What differs from Heuristic_simulation
| File | Change |
|---|---|
| `soc_safe_dmas.py` | the agent `storage_dmas_safe` |
| `run_simulations.py`, `validate_results.py` | short files; the shared code is in `..\common` |
| `<case>\storage_units.csv` | `bidding_EOM` = `storage_dmas_safe` |
| `<case>\config.yaml` | study case `dmas`; `bidding_strategy_params`: `final_soc: 0.5`, `bid_mode: simple` |

All other inputs are unchanged copies, also `forecasts_df.csv`: if the no-storage market is re-run with other inputs,
copy the new forecasts from `Heuristic_simulation`.

To add another agent (e.g. reinforcement learning), see `..\common\README.md`.

## Strategy
Full explanation with worked numerical examples: [`DMAS_STRATEGY.md`](DMAS_STRATEGY.md).

Each day a linear program finds the schedule with the highest arbitrage profit on the price forecast.
It is offered as one order per 15-min block (market: `pay_as_clear`). Daily limit prices, capped to 1-10,000:
- buy limit = average planned selling price x eta_c x eta_d - charging cost
- sell limit = average planned charging price / (eta_c x eta_d) + discharging cost

Delivery safety: the day starts from the SOC projected from accepted dispatch, and only energy stored at
the start of the day is sold (energy bought today is sold from the next day on). Each day is planned to end at
50 % SOC or more. ASSUME's own `storage_energy_optimization_dmas_simple` lacks these rules: in the January
test, accepted and delivered energy differed by 1,670 MWh (PSH) and 277 MWh (BESS).

## Results (M NPR, annual = 345 operating days; all validation checks pass)
| | PSH heuristic | PSH DMAS | BESS heuristic | BESS DMAS |
|---|---|---|---|---|
| Adjusted net revenue Jan | 15.17 | 38.64 | 23.97 | 36.19 |
| Adjusted net revenue Jun | 34.87 | 59.20 | 26.19 | 44.24 |
| Annual earning | 283.0 | 553.4 | 283.7 | 454.9 |
| Gap to ARR | 1,839.0 | 1,568.6 | 1,631.3 | 1,460.1 |

Notes:
- The forecast is the simulated no-storage MCP (nearly perfect foresight), so revenues are optimistic.
- The heuristic has no end-of-day SOC target; part of the difference may come from this.
