# IEX day-ahead market model: ESS arbitrage study

> **Note (14 Dec 2026):** set-up, how to run the scripts and the current folder layout are described in `README.md` in the project folder. Parts of the structure below (folders `A_…` to `E_…` in `03_simulation_runs`) describe the layout of 12 Dec 2026.

Research data, simulations and analysis for the paper *Evaluation of an Energy Storage Plant Participating in IEX Day-Ahead Market Using Agent-Based Modeling* (MDPI, review round 2).
The LaTeX manuscript is **not** in this folder. It is in `Desktop\claude\review round 2\Evaluation_of_a_Energy_Storage_Plant_…\Electricity.tex`.

This folder was audited and reorganised on **12 Dec 2026**:
* **Backup:** `Desktop\market anlaysis_BACKUP_2026-12-12` holds all 9,309 original files, hash-verified identical.
* **Moves:** 46 folder/file moves, listed in `file_movement_log.csv`.
* **Verification:** every original file was re-hashed at its new location; all 9,309 are present and unchanged (`move_verification.csv`, `data_inventory.xlsx` → sheet `move_verification`).
* **Deletions:** none. Only the two folders left completely empty (`Electricity Market`, `Electricity Market\Assume toolbox`) were removed.

---

## 1. Folder structure

| Folder | Contents |
|---|---|
| `01_raw_data/` | IEX aggregate demand/supply downloads and scraper scripts, digitized IEX bid curves, CEA daily generation reports (wind/hydro/biomass), external capacity-factor datasets |
| `02_processed_data/availability_factor_preparation/` | Availability-factor calculation: Renewables.ninja irradiance, hydro/wind/biomass workbooks → `*_availability_15min.csv` |
| `02_processed_data/public_GitHub_repo_snapshot/` | Snapshot of the public GitHub repo cited in the paper's Data Availability statement (`demand_df_extractor.ipynb`, input workbook, copies of results) |
| `03_simulation_runs/` | ASSUME simulation projects. **Scripts, `inputs/` and `outputs/` are kept together on purpose**: every script uses the relative paths `inputs_path="inputs"` and `csv_path="outputs"`. |
| ├ `A_PAPER_PSH_Jan_June_2026/` | **Paper:** PSH January and June runs (`examples_Jan.py`, `example_june.py`) |
| ├ `B_PAPER_BESS_Jan_4h_and_October_runs/` | **Paper:** BESS 4 h January and June runs, plus other October variants (1 h / 2 h BESS, alternative `Simulation for January 2026` set-up) |
| ├ `C_review_round_sensitivity_and_MonteCarlo_runs/` | Review-round runs: Monte Carlo ±5 % forecast error, thermal offer ×0.8 / ×1.2, 20 demand agents, no storage (newer ASSUME version) |
| ├ `D_archived_snapshot_24Oct_and_old_simulations/` | `Market modelling IEX.zip` (24 Oct snapshot, contains the PSH paper runs) and older Project B runs |
| └ `E_early_and_test_runs/` | Early ASSUME experiments (`IEX Modelling`, `Market Analaysis`, `IEX_Input_old`, `example_01a`) |
| `04_simulation_outputs/paper_market_orders/` | **Copies** of the four market-order files the paper's revenues were computed from (originals stay in `03_…`) |
| `05_analysis/` | Monte Carlo workbooks, dispatch/SOC plot data (Grafana exports), LCOS, idle-hour and charging workbooks, and `IEX_market_analysis_workbench/` (MAE/RMSE, MCV averages, DSM charges, price bands, supply/demand curves) |
| `06_paper_figures_and_tables/` | Manuscript zips and references (`MDPI_paper_materials`), responses to reviewers, methodology figure sources, earlier drafts, and `FIGURE_AND_TABLE_SOURCES.md` |
| `07_documentation/` | This README, inventories, mapping, logs, ASSUME presentations, literature, audit scripts |
| `08_unused_and_review_files/` | Other projects (conference papers, RESET) and other tools (SpineOPT, Spine Toolbox, PowerWorld, ASSUME example archive). **None of these is used in the paper.** |

Documentation files:
* `data_inventory.xlsx`: every file with its new and original path, type, size, date, classification, role, paper use, MD5 and number of identical copies.
* `data_source_mapping.xlsx`: dataset → script → run → outputs → paper figure/table, with evidence and confidence. Also the scan of all 86 market-order files and a figure/table source sheet.
* `market_order_csv_identification.md`: the detailed investigation of which market-order files the paper used.
* `audit_scripts/`: scripts used for the audit (market-order scan, run comparison, number search, move plan).

## 2. Data sources

| Source | Used for | Location |
|---|---|---|
| IEX DAM aggregate demand/supply curves, Jan and Jun 2026 | Demand agents (10 price bands of INR 1,000/MWh) | `01_raw_data/IEX_scraped_aggregate_demand_supply/` |
| IEX MCP / MCV, Jan and Jun 2026 | Price forecast (perfect foresight) and validation | `forecasts_df.csv` in each run; `05_analysis/IEX_market_analysis_workbench/` |
| CEA daily generation reports, 1 Jan–31 Jul 2026 | Wind, hydro and biomass availability factors | `01_raw_data/CEA_daily_generation_reports/` |
| ICED installed capacity 2026/27 | Supply-mix shares; availability normalisation | Inside the availability and input workbooks |
| Renewables.ninja India irradiance (MERRA-2, 1980–2024) | Solar availability factor | `02_processed_data/availability_factor_preparation/…/Solar/` |
| CEA / Danish Energy Agency technology catalogue | Generator costs and efficiencies | `02_processed_data/public_GitHub_repo_snapshot/…/First_Indian_Technology_Catalogue…pdf` |
| NEA DSM charges FY 2081/82–2082/83 | DSM figure | `05_analysis/IEX_market_analysis_workbench/modified DSM on FY 2081-82 & 82-83.xlsx` |

## 3. Workflow

```
IEX aggregate curves ──(demand_df_extractor.ipynb)──► demand_df.csv / demand_units.csv ─┐
CEA reports + ICED + Renewables.ninja ──(availability workbooks)──► availability_df.csv ─┤
CEA cost catalogue + installed mix ──► powerplant_units.csv, fuel_prices_df.csv ─────────┤
Actual IEX MCP ──► forecasts_df.csv ; storage_units.csv ; config.yaml ─────────────────┘
        │  03_simulation_runs/A_… or B_…/inputs/<scenario>/
        ▼
ASSUME (commit 4d2cb736, 6 Aug 2026)  ← examples_Jan.py / example_june.py / examples_Jan BESS_4_hours.py / example_june_BESS_4_hours.py
        ▼
outputs/<scenario>_iex_dam/  market_orders.csv, market_meta.csv, unit_dispatch.csv, …   (+ TimescaleDB → Grafana exports)
        ▼
Revenue = Σ accepted_price × accepted_volume × 0.25 h × 1.6 NPR/INR   (storage unit rows of market_orders)
Annual  = 5.67 × (Jan + Jun)
MCP/MCV validation, dispatch/SOC plots, LCOS, ARR and gap  (05_analysis/)
        ▼
Paper figures and tables  (see 06_paper_figures_and_tables/FIGURE_AND_TABLE_SOURCES.md)
```

### Paper simulation runs

| Paper result | Script | Inputs | Output (market orders) | Value |
|---|---|---|---|---|
| PSH Jan | `03_…/A_PAPER_PSH_Jan_June_2026/Market modelling IEX/examples_Jan.py` | `inputs/jan_2026` | `outputs/jan_2026_iex_dam/market_orders.csv` | 156.03 M NPR |
| PSH Jun | `…/A_…/example_june.py` | `inputs/June_2026` | `outputs/June_2026_iex_dam/market_orders.csv` | 119.02 M NPR |
| BESS 4 h Jan | `03_…/B_…/examples_Jan BESS_4_hours.py` | `inputs/jan_2026_BESS_4_hours` | `outputs/jan_2026_BESS_4_hours_iex_dam/market_orders.csv` | 144.50 M NPR |
| BESS 4 h Jun | `…/B_…/example_june_BESS_4_hours.py` | `inputs/June_2026_BESS_4_hours` | **CSV overwritten**; Excel copy in `04_simulation_outputs/paper_market_orders/` | 138.91 M NPR |

Annual totals: PSH 5.67 × (156.03 + 119.02) = 1,558.6; BESS 5.67 × (144.50 + 138.91) = 1,606.0 M NPR.

## 4. How to reproduce

1. **Use the ASSUME version from August 2026.** The copy at `C:\Users\Ashmita\assume` is commit `4d2cb736` (6 Aug 2026) from https://github.com/assume-framework/assume, with only one blank line changed. The current `D:\assume` (26 Nov 2026) gives different results because several storage bugs were fixed in between (#906, #908, #909, #927).
   Verified: June PSH re-run with `4d2cb736` → 119.02 M NPR, with all 2,688 block prices and 1,973 storage bids identical to the paper run. The other three runs have not been re-run.
2. **⚠ Do not run the paper scripts inside this folder.** Each script writes to `outputs/<scenario>_iex_dam/` and **overwrites** the paper output. This is how the BESS-June CSV was lost. Copy the run folder elsewhere and run it there:
   ```
   copy 03_simulation_runs\A_PAPER_PSH_Jan_June_2026\Market modelling IEX  → a new folder
   cd <new folder>
   set PYTHONPATH=C:\Users\Ashmita\assume
   python example_june.py
   ```
   The scripts use `data_format = "timescale"` (PostgreSQL/Grafana via Docker). For CSV output only, set `data_format = "local_db"`.
3. **Compute revenue** from the storage rows of `market_orders.csv` with the formula in Sec. 3 (`07_documentation/audit_scripts/scan_orders.py` does this for every file).

## 5. Known issues and uncertainties

Details are in `market_order_csv_identification.md`, Sec. 6.

1. **Revenue uses accepted orders, not physical dispatch.** PSH January accepted sales are 15,540 MWh, but `unit_dispatch.csv` shows 3,362 MWh discharged. This is consistent with ASSUME bug #908 in the version used.
2. **BESS January ran with η 0.97 and SOC 5–99 %;** the paper states η 0.95 and SOC 5–95 %.
3. **BESS June:** the original output CSV was overwritten, so the run's parameters cannot be confirmed.
4. **The end-of-month SOC correction (Eq. 13) is not applied** to the reported revenues.
5. **Each simulated "month" is about 28 days** (the runs end 29 Jan and 28 Jun).
6. **Not traced to any file:**
   * discharge energies (`tab:discharge_comparison`)
   * end-of-month SOC percentages
   * June MAE/RMSE
   * reserve hours (`tab:gap`)
   * 3-year MCP statistics (4,707 / 541.56)
   * price duration curves
   * the Monte Carlo −6.8 % / −5.2 % figures
7. **Inconsistent file names:**
   * `05_analysis/SOC_and_dispatch_plots/market_orders Jun 2026 BESS 2 hours.xlsx` contains the **4-hour** run.
   * `Jan 2026 PSH 6 hr storage dispatch.csv` contains **BESS** data.
   * `example_june_no_storage.py` (C folder) runs the `June_2026 No storage thermal 0.8` scenario.
   * Folders named `jan_2026` in B and C are a 100 MWh BESS test run, **not** the PSH paper run.
8. **Duplicates:**
   * `06_…/MDPI_paper_materials/June and Jan market order with monte carlo` and `…/mehod and materials` are byte-identical copies of the folders in `05_analysis` and `02_processed_data`.
   * `data_inventory.xlsx` gives the number of identical copies for every file.
9. **Broken absolute paths** (they pointed outside the project before the reorganisation and were not changed):
   * `analyze.py` points to `C:\Users\Ashmita\Desktop\June and Jan market order with monte carlo`.
   * The wind-data extract scripts point to `C:\Users\Ashmita\Downloads\wind data`.
