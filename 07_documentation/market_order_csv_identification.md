# Market order CSV identification

**Paper:** *Evaluation of an Energy Storage Plant Participating in IEX Day-Ahead Market Using Agent-Based Modeling* (MDPI, review round 2; LaTeX source `Electricity.tex` in `Desktop\claude\review round 2\…`).
**Audit date:** 12 Dec 2026. **Project folder:** `Desktop\market anlaysis` (the folder name is spelled *anlaysis*).

Paths below are given twice: **original** (before the reorganisation on 12 Dec 2026) and **current**.

---

## 1. What a "market order CSV" is in this project

In the ASSUME toolbox, `market_orders.csv` is a **simulation output**, not an input. ASSUME writes it to `outputs/<scenario>_<study_case>/market_orders.csv`. It records every bid submitted by every agent for every 15-minute block: bid price, bid volume, and the accepted price and volume after market clearing.

The simulation **inputs** are the scenario folder `inputs/<scenario>/`:

| Input file | Content |
|---|---|
| `demand_df.csv`, `demand_units.csv` | 10 inflexible demand agents built from the IEX aggregate demand curve (paper §Demand Data) |
| `powerplant_units.csv`, `fuel_prices_df.csv` | Generation agents (paper §Generation data) |
| `availability_df.csv` | Availability factors for solar, wind, hydro and biomass (paper §Availability factor) |
| `forecasts_df.csv` | Price forecast given to the storage agent (actual IEX MCP, i.e. perfect foresight) |
| `storage_units.csv` | PSH or BESS parameters |
| `config.yaml` | Market setup (paper table `tab:iex_market_data`) and simulation period |

The paper's revenues (table `tab:arr` and §Comparison of PSH and BESS arbitrage performance) were calculated **from the storage unit's rows in `market_orders`**:

```
revenue [M NPR] = Σ accepted_price × accepted_volume × 0.25 h × 1.6 NPR/INR / 1e6
                  (accepted_volume > 0 = sell/discharge, < 0 = buy/charge)
```

This formula reproduces all four reported monthly revenues to two decimals (Sec. 3). It is the same calculation as `analyze.py` in the Monte Carlo folder, restricted to the storage unit.

## 2. Method

1. Found every file whose name contains `market_order`: **85 CSV/XLSX files** (many are byte-identical copies, identified by MD5 hash).
2. For each file, computed storage-unit revenue, accepted sell and buy energy, mean MCP, simulation name, and the time range covered. The full table is in `data_source_mapping.xlsx`, sheet `market_orders_scan`.
3. Compared the results with the paper's monthly revenues: PSH Jan 156.03, PSH Jun 119.02, BESS Jan 144.50, BESS Jun 138.91 M NPR. Annual figures: 5.67 × (Jan + Jun) = 1,558.6 (PSH) and 1,606.0 (BESS).
4. For each matching file, located the script (`example = "…"` → scenario → `inputs/<scenario>`) and the run's `storage_meta.csv` (parameters actually used).
5. Re-ran June PSH from the saved inputs (scratch folder, project untouched) with two ASSUME versions to test reproducibility (Sec. 5).

## 3. Result: the four market order files behind the paper

### 3.1 PSH, January 2026: 156.03 M NPR ✔ exact
| | |
|---|---|
| File | `market_orders.csv`, simulation `jan_2026_iex_dam`, unit `Storage Nepal` |
| Original path | `Electricity Market\Assume toolbox\IEX_Indian Market Modelling\Market modelling used in paper\Market modelling IEX\outputs\jan_2026_iex_dam\market_orders.csv` |
| Current path | `03_simulation_runs\A_PAPER_PSH_Jan_June_2026\Market modelling IEX\outputs\jan_2026_iex_dam\market_orders.csv` |
| Copy | `04_simulation_outputs\paper_market_orders\PSH_Jan2026_market_orders__run_jan_2026_iex_dam.csv`; also inside the zip in `03_simulation_runs\D_archived_snapshot_24Oct_and_old_simulations\Market modelling IEX.zip` |
| Created | 18 Oct 2026 16:58 |
| Script | `examples_Jan.py` (same folder): `example = "Jan_2026"` → `scenario "jan_2026"`, `study_case "iex_dam"` |
| Inputs | `…\Market modelling IEX\inputs\jan_2026\` |
| Storage used (`storage_meta.csv`) | 600 MWh, 100 MW, min SOC 1 %, max SOC 100 %, η_charge 0.83 / η_discharge 0.89 (the export labels are swapped; see Sec. 6) |
| Uniqueness | **The only copy of this run.** Every other folder named `jan_2026` holds a different run (a 100 MWh BESS) and gives 204.6 M NPR. The `powerplant_units.csv` of this run also differs from all other January input sets. |

### 3.2 PSH, June 2026: 119.02 M NPR ✔ exact
| | |
|---|---|
| File | `market_orders.csv`, simulation `June_2026_iex_dam`, unit `Storage Nepal` |
| Original path | `Electricity Market\Assume toolbox\IEX_Indian Market Modelling\Market modelling used in paper\Market modelling IEX\outputs\June_2026_iex_dam\market_orders.csv` |
| Current path | `03_simulation_runs\A_PAPER_PSH_Jan_June_2026\Market modelling IEX\outputs\June_2026_iex_dam\market_orders.csv` |
| Identical copies (same MD5) | `03_simulation_runs\B_PAPER_BESS_Jan_4h_and_October_runs\outputs\June_2026_iex_dam\market_orders.csv`; `02_processed_data\public_GitHub_repo_snapshot\…\Results\market_orders June.csv`; `04_simulation_outputs\paper_market_orders\PSH_Jun2026_…csv` |
| Created | 18 Oct 2026 20:10 |
| Script | `example_june.py`: `example = "June_2026"` → `inputs\June_2026` |
| Storage used | Same as 3.1 |
| **Not** the paper run | `03_simulation_runs\C_review_round_…\outputs\June_2026_iex_dam\market_orders.csv` was re-run on 10 Dec with identical inputs but a newer ASSUME version, and gives 86.76 M NPR |

### 3.3 BESS 4 h, January 2026: 144.50 M NPR ✔ exact
| | |
|---|---|
| File | `market_orders.csv`, simulation `jan_2026_BESS_4_hours_iex_dam`, unit `BESS Nepal` |
| Original path | `Market modelling IEX\outputs\jan_2026_BESS_4_hours_iex_dam\market_orders.csv` |
| Current path | `03_simulation_runs\B_PAPER_BESS_Jan_4h_and_October_runs\outputs\jan_2026_BESS_4_hours_iex_dam\market_orders.csv` |
| Identical copies | `03_simulation_runs\C_review_round_…\outputs\jan_2026_BESS_4_hours_iex_dam\market_orders.csv`; CSV and XLSX copies in `05_analysis\SOC_and_dispatch_plots\` and `02_processed_data\public_GitHub_repo_snapshot\…\Results\` |
| Created | 30 Oct 2026 18:37 |
| Script | `examples_Jan BESS_4_hours.py`: `example = "Jan_2026_BESS_4hours"` → `inputs\jan_2026_BESS_4_hours` |
| Inputs | Same demand, availability, forecasts, fuel and power plants as PSH January (identical MD5); only `storage_units.csv` differs |
| Storage used | 400 MWh, 100 MW, **η 0.97 / 0.97, SOC 5–99 %**. ⚠ The paper (§Energy Storage System, table `tab:storage_efficiency`, §LCOS of BESS) states η 0.95 / 0.95 and SOC 5–95 %. |

### 3.4 BESS 4 h, June 2026: 138.91 M NPR ✔ exact, but only an Excel copy survives
| | |
|---|---|
| Matching files | XLSX only, simulation `June_2026_BESS_4_hours_iex_dam`, unit `Nepal_BESS` |
| Original paths | `Day_Ahead_Market_Simulation_in_Assume-main\…\Results\market_orders Jun 2026 BESS 4 hours.xlsx`; `Electricity Market\Assume toolbox\IEX_Indian Market Modelling\Plots for SOC and Dispatch\market_orders Jun 2026 BESS 2 hours.xlsx` (**misnamed "2 hours"; it contains the 4-hour run**, 30 Oct 18:01) |
| Current paths | `02_processed_data\public_GitHub_repo_snapshot\…\Results\…`; `05_analysis\SOC_and_dispatch_plots\…`; copy in `04_simulation_outputs\paper_market_orders\BESS4h_Jun2026_…XLSX_ONLY_original_CSV_overwritten.xlsx` |
| Script | `example_june_BESS_4_hours.py` → `inputs\June_2026_BESS_4_hours` |
| ⚠ Original CSV lost | Both `outputs\June_2026_BESS_4_hours_iex_dam\` folders were overwritten by later re-runs: 1 Nov (B folder, 146.39 M) and 24 Nov (C folder, 71.40 M). The storage parameters of the 138.91 run therefore cannot be confirmed. The current `storage_units.csv` says η 0.95 / 0.95, SOC 5–95 %, as in the paper. |

## 4. Market order files NOT used for the paper's revenues

Each is excluded because its recomputed revenue does not match any paper value.

| Location (current) | Revenue (M NPR) | What it is |
|---|---|---|
| `05_analysis\MonteCarlo_market_order_analysis\market_orders Jan .xlsx` | 104.94 | PSH Jan, run `example_01c_eom_only` (different January setup) |
| same folder, `market_orders June.xlsx` | 86.76 | PSH June re-run with newer ASSUME |
| same folder, `market_orders Jan Monte carlo.xlsx` / `montecarlo june.xlsx` | 103.27 / 90.13 | Monte Carlo (±5 % forecast error) runs |
| `06_paper_figures_and_tables\MDPI_paper_materials\June and Jan market order with monte carlo\` | same as above | Byte-identical duplicate of the folder above |
| `03_…\B_…\Simulation for January 2026\outputs\example_01c_eom_only` / `example_01c BESS_eom_only` | 122.95 / 101.32 | Alternative January setup (eom_only) |
| `03_…\B_…\outputs\jan_2026_iex_dam` | 204.6 | 100 MWh BESS with η 0.98 (test run), **not** the PSH paper run despite the same folder name |
| `03_…\B_…\outputs\jan_2026_BESS*`, `June_2026_BESS*`, `*2_hours*` | 26–146 | 1 h / 2 h BESS variants and later re-runs |
| `03_…\C_review_round_…\outputs\*` and `…\Simulation for January 2026\outputs\*` | various | Review-round sensitivity runs (thermal ×0.8 / ×1.2, 20 demand agents, no storage, Monte Carlo), produced with the newer ASSUME version |
| `05_analysis\ESS_idle_hour_calculation\*`, `05_analysis\energy_charging_discharging\*` | 71.4–104.9 | Copies of non-paper runs (`example_01c…`, the 24 Nov BESS June re-run) |
| `03_…\D_archived_…\old simulations\Project B\…`, `03_…\E_early_and_test_runs\…`, `07_documentation\ASSUME_presentations\Example 2 used in ppt\` | n/a or no storage | Early experiments and tutorial examples |
| `05_analysis\plot_in_colab\market_orders.csv` | −151.5 | Early example_01c run |

**Different experiments used different setups.** The paper's PSH runs and BESS-January run use the `jan_2026` / `June_2026` scenario family with study case `iex_dam`. The sensitivity analyses in the review round (Monte Carlo, thermal ×0.8 / ×1.2, 20 demand agents) were run later, partly with the alternative `example_01c` January setup and the newer ASSUME version. Their absolute revenues are therefore not directly comparable with the base-case values in table `tab:arr`.

## 5. Reproducibility test

* Re-running June PSH from the saved inputs with **ASSUME commit `4d2cb736` (6 Aug 2026), located at `C:\Users\Ashmita\assume`**, reproduced the paper run **exactly**: 119.02 M NPR, all 2,688 block MCPs identical, all 1,973 storage bids identical.
* The current install, `D:\assume` (commit `1f3253f7`, 26 Nov 2026, re-cloned 2 Dec), gives **86.76 M NPR** from the same inputs. Between the two versions the ASSUME developers fixed several storage bugs: #908 "SoC limit ignoring already committed power", #909 "stale storage SoC", #906 "storage ramping", #927 "swapped storage efficiencies in the unit export".
* Only June PSH was re-run. The other three paper runs are expected, but not verified, to reproduce with the same ASSUME version.
* The run used a placeholder for the `psycopg2` package (only needed for PostgreSQL error handling) and a local SQLite database instead of TimescaleDB.

## 6. Issues found (for the authors and reviewers)

1. **Accepted market orders exceed physically feasible dispatch.** In PSH January, accepted sales total 15,540 MWh against 5,162 MWh of purchases. A 600 MWh plant could discharge at most about 4,080 MWh, and `unit_dispatch.csv` shows 3,362 MWh actually discharged. The paper's revenues use accepted orders, so they include energy the plant never delivered. This is consistent with ASSUME bug #908 in the version used.
2. **The BESS-January parameters differ from the paper** (η 0.97 vs 0.95; max SOC 99 % vs 95 %).
3. **The end-of-month SOC correction (Eq. 13) is not applied.** The reported 156.03 / 119.02 / 144.50 / 138.91 are raw sums.
4. **Each simulated "month" covers about 28 days.** The runs end on 29 Jan 02:00 and 28 Jun 02:00 (2,784 and 2,688 blocks).
5. **Discharge energies in table `tab:discharge_comparison`** (8,626 / 14,657 / 10,069 / 11,980 MWh): no file in the project reproduces these numbers.
6. **The end-of-month SOCs in §Adjustment for artificial revenue do not match the runs:**

   | | Paper | Run |
   |---|---|---|
   | PSH Jan | 7.92 % | 11.4 % (7.92 % is the value one step earlier) |
   | BESS Jan | 11.4 % | 35.3 % |
   | PSH Jun | 38.5 % | 35.0 % |
   | BESS Jun | 45.1 % | 25 % |

7. **Swapped efficiency labels are not an error.** `storage_meta.csv` of the paper runs shows 0.89 charge / 0.83 discharge. This is an export-label bug in that ASSUME version (`storage.py` lines 607–608, fixed upstream in #927); the simulation applied 0.83 charging and 0.89 discharging as the paper states.
8. **Table `tab:error_comparison`, June** (MAE 1,960.38, RMSE 2,336.67): the only MAE workbook found gives 1,863.91 and 2,297.60. The January values match it.
9. **Running a paper script again overwrites its outputs**, because outputs go to `outputs/<scenario>_iex_dam/`. This is how the BESS-June CSV was lost. Copies are kept in `04_simulation_outputs\paper_market_orders\`.
