# IEX DAM storage re-run (review round 2), 2026-12-12

Documentation: USER_GUIDE.md (step by step, every script and function), SOURCES.md (where every input
file comes from), this README (technical summary).

## Cases
| Folder | Plant | Month | Fleet | Forecast |
|---|---|---|---|---|
| iex2026_jan_nostorage / iex2026_jun_nostorage | none | Jan / Jun | June fleet (7de4c2c5) for both months | - |
| iex2026_jan_psh, iex2026_jan_bess | PSH / BESS | Jan 2026 | same | simulated no-storage MCP (Jan) |
| iex2026_jun_psh, iex2026_jun_bess | PSH / BESS | Jun 2026 | same | simulated no-storage MCP (Jun) |

Storage (as in the paper): PSH 100 MW / 600 MWh, eta 0.83/0.89, SOC 1-100 %; BESS 100 MW / 400 MWh,
eta 0.95/0.95, SOC 5-95 %; both start at 50 %, no end-of-month SOC target (initial-SOC correction applied).
Market: opens 22:00, closes 00:00, delivers 96 x 15 min from 00:00; price band 1-10,000 INR/MWh.
Input provenance: SOURCES.md.

January demand (corrected 2026-12-12): demand_df.csv is the Project B file
(`Electricity Market\Assume toolbox\IEX_Indian Market Modelling\Simulation_files_used in paper\old
simulations\Project B\inputs\example_01c\demand_df.csv`, md5 d2eab05e), which matches the scraped IEX
January aggregate demand curve exactly. The January demand file used in the later original runs
(cf39d5cf) did not match the IEX curve (corr 0.68, ~3,000 MW less demand) and caused January r = 0.14.
June demand matches the IEX curve exactly. Availability (8b5c2edf) matches the ICED-based workbooks
(Daily_Wind_Generation.xlsx, Daily_Biomass_Generation.xlsx).

Market validation (no-storage runs vs actual IEX MCP, INR/MWh):
| | sim mean | actual mean | MAE | RMSE | r | daily spread sim / actual |
|---|---|---|---|---|---|---|
| Jan | 4,850.99 | 3,864.46 | 1,856.65 | 2,260.67 | 0.537 | 5,423.01 / 6,739.86 |
| Jun | 4,835.79 | 5,168.22 | 1,915.77 | 2,349.29 | 0.769 | 5,944.25 / 8,818.95 |

## Steps
Python: Anaconda environment `assume_dmas` (`conda activate assume_dmas`), or the ASSUME venv
`C:\Users\Ashmita\Desktop\claude\assume\.venv\Scripts\python.exe`; both use the same ASSUME code and give
byte-identical results (checked 2026-12-12). Beginner instructions: USER_GUIDE.md.
1. `python run_simulations.py iex2026_jan_nostorage` and `... iex2026_jun_nostorage`
2. `python make_forecasts.py`   (no-storage MCP -> forecasts_df.csv of the storage cases;
   the actual-MCP forecast is kept as forecasts_df_actual_mcp.csv)
3. `python run_simulations.py iex2026_jan_psh` (one case per call), same for jan_bess, jun_psh, jun_bess
4. `python validate_results.py` -> outputs/results_summary.csv/.md, outputs/annual_summary.csv
   (annual = 345/61 x (Jan + Jun): 345 operating days, as in the LCOS/ARR assessment)

## Strategy: soc_safe_storage.py (storage_energy_heuristic_safe)
Same price rule as ASSUME's storage_energy_heuristic_flexable (12 h before/after mean; sell above at
mean/eta_d, buy below at mean*eta_c, no bid when equal). Three fixes:
1. The day's starting SOC is projected from all dispatch already accepted. ASSUME still holds the
   initial 50 % for the next day when bids are made (22:00), so the original strategy believed the
   plant was half full every day - the cause of the original undeliverable bids.
2. Bids are sized with two projected SOCs (discharge-only and charge-only), so any subset of
   accepted bids is deliverable.
3. The projected SOC is written into the next day's slots, because ASSUME's Storage.set_dispatch_plan
   re-checks accepted volumes from the SOC stored at the day's first accepted slot.

## Monte Carlo: forecast error +/-5 % (monte_carlo/)
- Perturbation: forecast x U(0.95, 1.05), independent per 15-min slot, capped to 1-10,000 INR/MWh
  (same as the original June Monte Carlo forecast file: ratio range 0.95-1.05, sd 0.027).
- 10,000 replications per case on fast_storage_market.py, a replica of the ASSUME case (market
  clearing loop of PayAsClearRole + the SOC-safe strategy). It reproduces the four ASSUME runs exactly
  (replica_check.csv) and one perturbed-forecast run per case in full ASSUME (spot_check_assume.py,
  seed 101: identical energies, revenues and end SOC). ~0.25 s per run instead of ~1 min.
- Run: `python run_mc.py <case...> --n 10000` (resumes if stopped), then `python summarize_mc.py`
  -> results/mc_summary.csv (monthly), results/mc_annual.csv (annual, Jan and Jun runs paired by index).

## Checks (validate_results.py) - all pass for all four cases
no missing slots; SOC within limits; energy balance closes; accepted volume = executed dispatch;
net revenue <= discharged energy x price cap.

## Reviewer 3, Comment 1: strategy applied to actual IEX prices
`python actual_price_arbitrage.py` -> outputs/actual_price_comparison.csv. Same rule and SOC limits, actual IEX MCP as
forecast, plant as price-taker (bid accepted if the actual MCP clears it), settled at the actual MCP.
Annual (345 d): PSH 283.0 -> 561.6, BESS 283.7 -> 387.2 M NPR.

## Result storage
`run_simulations.py --db csv|local_db|timescale` (or DATA_FORMAT at the top). CSV is always written.
local_db -> outputs/local_db/assume_db.db (SQLite); timescale -> postgresql+psycopg://assume:assume@localhost:5432/assume
(start with `docker compose up -d` in C:\Users\Ashmita\Desktop\claude\assume; Grafana http://localhost:3000).
Docker Desktop runs the containers assume_db and assume_grafana (they restart automatically); tested
2026-12-12 from assume_dmas with --db timescale. Docker is not needed for CSV or local_db.

## Key results (2026-12-12; M NPR, annual = 345 operating days)
| | PSH | BESS |
|---|---|---|
| Adjusted net revenue Jan / Jun | 15.17 / 34.87 | 23.97 / 26.19 |
| Annual earning / revenue gap | 283.0 / 1,839.0 | 283.7 / 1,631.3 |
| Monte Carlo ±5 %: mean (sd) | 284.5 (1.1) | 281.0 (1.2) |
| Strategy on actual IEX prices | 561.6 | 387.2 |

## Figures
`python plot_figures.py [--copy-to <paper images folder>]` -> outputs/figures/*.pdf|png (12 paper figures, same file
names as in Electricity.tex; --copy-to backs up the old ones to images/old_<date>/). Needs matplotlib (base env).
