# IEX day-ahead market: energy storage arbitrage study

Data, simulations and analysis scripts for the paper *Evaluation of an Energy Storage Plant
Participating in IEX Day-Ahead Market Using Agent-Based Modeling* (MDPI, review round 2).

## Project overview

The project models the Indian Energy Exchange (IEX) day-ahead market (DAM) for January and June
2026 with the agent-based simulation framework **ASSUME**, and evaluates two 100 MW storage plants
that would sell and buy energy in that market:

- a **pumped storage hydro plant (PSH)**: 600 MWh, efficiency 0.83 / 0.89
- a **battery energy storage system (BESS)**: 400 MWh, efficiency 0.95 / 0.95

The market model has:
- **Demand:** 10 demand agents built from the actual IEX aggregate demand curves.
- **Supply:** generators grouped by technology (coal, lignite, gas, hydro, nuclear, wind, solar,
  biomass). They bid at marginal cost, with availability factors taken from CEA daily generation
  reports and Renewables.ninja irradiance.
- **Storage strategy:** a heuristic arbitrage rule with a state-of-charge (SOC) safety limit.

The example scripts:

1. **Prepare the input data:** availability factors (hydro, solar, wind, biomass) and the demand units.
2. **Run the market simulations:** with and without storage, plus a thermal-availability
   sensitivity test.
3. **Analyse the results:**
   - price and volume errors against actual IEX data (MAE, RMSE, r)
   - price-duration curves and daily price spreads
   - monthly and annual storage revenue, and the revenue gap to the annual revenue requirement
   - revenue with actual IEX prices
   - hours available for reserve and their potential value

Every number in the paper's results tables can be regenerated with these scripts.

## Directory structure

```
market anlaysis/
├── README.md                    this file
├── environment.yml              conda environment "iex_analysis" (all libraries, pinned versions)
├── setup_env.bat                ONE-CLICK SETUP: installs conda if needed and creates the environment
├── run_all_examples.bat         runs all offline example scripts (data preparation + analysis)
├── run_market_simulations.bat   re-runs the ASSUME market simulations (about 15-25 min)
├── run_dmas_simulations.bat     PSH and BESS with the DMAS bidding agent (about 5-10 min, not in the paper)
├── start_grafana.bat, stop_grafana.bat   OPTIONAL: charts of the simulations in the browser (Docker)
├── setup_env.sh, run_all_examples.sh, run_market_simulations.sh, run_dmas_simulations.sh, start_grafana.sh, stop_grafana.sh   the same for macOS / Linux
├── tools/                       helper scripts (find conda, activate the environment; .bat and .sh)
├── grafana/                     optional Grafana set-up (database, dashboards, README)
├── vendor/                      ASSUME wheel (development build used for the paper) + its MIT licence
│
├── 01_raw_data/                 raw input data (bundled)
│   ├── CEA_daily_generation_reports/        211 daily CEA reports (Jan-Jul 2026) + extract scripts
│   ├── IEX_scraped_aggregate_demand_supply/ IEX aggregate demand/supply curves + scraper scripts
│   ├── IEX_market_snapshot/                 IEX DAM market snapshots (actual MCP / MCV), Jan and Jun 2026
│   ├── IEX_actual_MCP_MCV/                  actual 15-min MCP and MCV used in the figures
│   ├── renewable ninja irradiation/         Renewables.ninja India irradiance (MERRA-2)
│   ├── generation_data/, Niti/              technology catalogue, generation data
├── 02_processed_data/           availability factors, demand units, cost data (scripts + outputs)
├── 03_simulation_runs/
│   ├── Heuristic_simulation/    the paper's runs: ASSUME scenarios (inputs per case), heuristic strategy, scripts
│   ├── DMAS_simulation/         PSH and BESS with the DMAS (optimisation) bidding agent, not in the paper
│   └── common/                  shared code of the bidding agents; how to add another one (e.g. RL)
├── 04_simulation_outputs/       results of the validated runs (<case>_iex_dam/), summaries, figures; dmas/ = DMAS agent
├── 05_analysis/                 one folder per analysis of the paper (script + results + README)
├── 06_paper_figures_and_tables/ manuscript sources, figure/table source map, reviewer responses
├── 07_documentation/            data inventory, data-source mapping, audit scripts, literature
└── 08_unused_and_review_files/  other projects and tools, not used in the paper
```

The GitHub branch `round2-portable` leaves out `06_paper_figures_and_tables`,
`07_documentation/literature`, `07_documentation/ppt` and `08_unused_and_review_files` (see `.gitignore`).

The project keeps its data in the numbered folders (`01_raw_data` to `04_simulation_outputs`)
instead of a single `data/` folder. Each dataset stays next to the scripts that produce or use it,
as documented in `07_documentation/data_source_mapping.xlsx`.

> **Unzipping the GitHub download:** extract into a short folder such as `C:\DAM\`. Windows' built-in "Extract All" adds the long folder name `Day_Ahead_Market_Simulation_in_Assume-round2-portable` twice, which can push some paths past Windows' 260-character limit. Using `git clone` or 7-Zip avoids the problem.

## One-click setup (Windows)

1. **Unzip / copy** the project folder anywhere, e.g. `D:\Projects\market anlaysis`. Spaces in the
   path are fine.
2. **Double-click `setup_env.bat`.** It will:
   1. Look for an existing Miniforge, Miniconda or Anaconda installation.
   2. If there is none, download **Miniforge** (about 160 MB, conda-forge) and install it silently
      for the current user into `%USERPROFILE%\miniforge3`. No administrator rights are needed, and
      there is no Terms-of-Service prompt.
   3. Create the conda environment **`iex_analysis`** from `environment.yml`, with Python 3.12 and
      pinned versions of numpy, pandas, matplotlib, openpyxl, scikit-learn, etc. It also installs
      ASSUME from the bundled wheel in `vendor/`. If the environment already exists, it is updated.
   4. Check that all libraries import.

   This takes about 5–15 minutes and needs an internet connection only during this step.
3. When the window shows **"Setup complete."**, press a key to close it.

Manual alternative, from any conda prompt opened in the project folder:

```
conda env create -f environment.yml
conda activate iex_analysis
```

## Setup on macOS / Linux

The Python code runs unchanged on macOS (Apple Silicon and Intel) and Linux. Instead of the `.bat`
files, use the matching `.sh` scripts from a terminal opened in the project folder:

```bash
bash setup_env.sh               # finds conda or installs Miniforge into ~/miniforge3, creates "iex_analysis"
bash run_all_examples.sh        # all offline example scripts (~2 min)
bash run_market_simulations.sh  # re-run the ASSUME market simulations (~15-25 min)
bash run_dmas_simulations.sh    # PSH and BESS with the DMAS bidding agent (~5-10 min)
bash start_grafana.sh           # optional: Grafana charts (needs Docker)
```

`setup_env.sh` does the same as `setup_env.bat`: it looks for Miniforge/Miniconda/Anaconda in the usual
places (`~/miniforge3`, `~/miniconda3`, `~/anaconda3`, `/opt/conda`, Homebrew), installs Miniforge if none
is found (`curl` or `wget` needed), creates or updates the environment, and checks the imports.
For single scripts, run `conda activate iex_analysis` and then the `python ...` commands below
(use `/` instead of `\` in the paths).

Options for the `.sh` scripts:

- `IEX_ENV=<name>` uses another conda environment.
- `IEX_NO_CONDA=1` skips conda and uses the `python` already on the PATH, for example your own venv
  with the packages of `environment.yml`.

Fonts: the figures use Times New Roman. macOS has it; on Linux, matplotlib falls back to another serif
font unless Times New Roman is installed (e.g. `sudo apt install ttf-mscorefonts-installer`, then delete
`~/.cache/matplotlib`).

## How to run the examples

### Everything at once

| Batch file | What it does | Time |
|---|---|---|
| `run_all_examples.bat` | All offline example scripts in order: data preparation → post-processing of the bundled simulation results → all analyses of the paper. At the end it lists any script that failed. | ~2 min |
| `run_market_simulations.bat` | Re-runs the ASSUME market simulations (8 runs), validation, figures and the thermal sensitivity test. The bundled results in `04_simulation_outputs` are replaced by the re-run, which gives the same numbers. | ~15–25 min |
| `run_dmas_simulations.bat` | PSH and BESS with the DMAS (optimisation-based) bidding agent (4 runs) and validation. Not in the paper; results go to `04_simulation_outputs\dmas`. | ~5-10 min |
| `start_grafana.bat` | **Optional.** Starts Grafana (charts at http://localhost:3000) with Docker, and offers to install Docker Desktop if it is missing. If it is running, `run_market_simulations.bat` and `run_dmas_simulations.bat` also store their results there. See `grafana\README.md`. | some minutes the first time |

Double-click the batch file, or run it from a command prompt in the project folder.

### Single scripts

Open **Miniforge Prompt** (or Anaconda Prompt) and activate the environment:

```
cd /d "<project folder>"
conda activate iex_analysis
```

Then run any script. Each script finds its data relative to its own location, so it can be started
from any folder:

| Step | Command (from the project folder) | Output |
|---|---|---|
| Daily wind / biomass generation from CEA reports | `python "01_raw_data\CEA_daily_generation_reports\wind_data_extract.py"` (and `Bagess_data_extract.py`) | `Daily_Wind_Generation_extracted.xlsx`, `Daily_Biomass_Generation_extracted.xlsx` (the hand-edited `Daily_*_Generation.xlsx` workbooks with capacity and availability factor are left unchanged) |
| Hydro availability factor | `python "02_processed_data\availability_factors\hydro\availability_factor_hydropower.py"` | `Hydro_availability_15min.csv` |
| Solar availability factor | `python "02_processed_data\availability_factors\solar\solar_availability_factor.py"` | `solar_availability_df.csv` |
| Wind and biomass availability factor | `python "02_processed_data\availability_factors\wind and biomass\Availabity_factor_wind_biomass.py" --start 2026-01-01 --end 2026-01-31` | `re_data\*_availability_15min_*.csv` |
| Demand units from IEX aggregate demand | `python "02_processed_data\demand_units\demand_units_extractor.py"` | `demand_units\output\`, `plots\` |
| Market simulation (one case per call) | `python "03_simulation_runs\Heuristic_simulation\run_simulations.py" iex2026_jan_nostorage` | `04_simulation_outputs\<case>_iex_dam\` |
| Price forecasts for the storage cases | `python "03_simulation_runs\Heuristic_simulation\make_forecasts.py"` | `forecasts_df.csv` of the storage cases |
| Validation of the runs | `python "03_simulation_runs\Heuristic_simulation\validate_results.py"` | `04_simulation_outputs\results_summary.md` |
| Paper figures | `python "03_simulation_runs\Heuristic_simulation\plot_figures.py"` | `04_simulation_outputs\figures\` |
| MCP / MCV error metrics | `python "05_analysis\mcp_error_metrics\mcp_error_metrics.py"` (and `mcv_error_metrics`) | `mcp_error_summary.csv` |
| Price duration curves | `python "05_analysis\Price_duration plot _and_analysis\price_duration_analysis.py"` | `figures\`, `duration_stats_*.csv` |
| Monthly / annual storage metrics and revenue gap | `python "05_analysis\monthly_annual_storage_metrics\monthly_storage_metrics.py"` (then `annual_storage_metrics.py`) | `*_storage_metrics.csv` |
| Calculation workbook with Excel formulas | `python "...\make_calculation_excel.py"` (same folder) | `storage_revenue_calculation.xlsx` |
| Simulated vs actual IEX prices (Table 11) | `python "05_analysis\storage revenue compartion actual and simulated\actual_vs_simulated_revenue.py"` | `table11_actual_vs_simulated.csv` |
| Reserve availability (Table 13) | `python "05_analysis\Reserve availability and potential calculations\reserve_availability.py"` | `table13_reserve.csv` |
| Thermal availability sensitivity | `python "05_analysis\thermal_sensitivity\thermal_sensitivity.py"` | `thermal_sensitivity\thermal_availability_results.csv` |
| Storage with the DMAS bidding agent (not in the paper; one case per call) | `python "03_simulation_runs\DMAS_simulation\run_simulations.py" iex2026_jan_psh`, then `validate_results.py` in the same folder | `04_simulation_outputs\dmas\` |
| Monte Carlo (±5 % forecast error, 10,000 runs per case, several hours) | `python "03_simulation_runs\Heuristic_simulation\monte_carlo\run_mc.py"`, then `summarize_mc.py` | `monte_carlo\results\` |

Most analysis folders have their own `README.md` with the formulas. The simulation workflow is
explained step by step in `03_simulation_runs\Heuristic_simulation\USER_GUIDE.md`.

## Offline data note

**All datasets are bundled in the project folder**, so no internet connection is needed after
`setup_env.bat` has created the environment:

- **IEX data:** aggregate demand/supply curves, market snapshots, and actual MCP/MCV.
- **CEA data:** daily generation reports for 1 Jan – 31 Jul 2026.
- **Hydro capacity-factor workbook:** the local copy of the file from the public GitHub repository,
  which has identical data.
- **Renewables.ninja irradiance.**
- **Simulation inputs and results:** all scenario inputs and the validated simulation results.

The scripts use relative paths (each one finds the project folder from its own location), so they
work wherever the project folder is placed.

Exceptions:
- **IEX scrapers:** the three scripts in `01_raw_data\IEX_scraped_aggregate_demand_supply\`
  (`Scrapping.py`, `IEX_data_scraping.py`, `IEX_MCP_download.py`) download **new** data from the IEX
  website with Selenium and Google Chrome, so they need internet and Chrome. They are not needed to
  reproduce the paper: their output is already bundled.
- **New CEA dates:** `Availabity_factor_wind_biomass.py` uses the bundled CEA reports and only
  downloads a report if you ask for a date that is not bundled.

## Verification

The set-up was tested on 14 Dec 2026 with a fresh environment created from `environment.yml`:

- **Imports:** all libraries, including the bundled ASSUME wheel, import correctly.
- **Example scripts:** `run_all_examples.bat` runs all 24 scripts without errors.
  - The regenerated outputs match the bundled ones. CSV files and PNG figures are identical; PDF
    and Excel files differ only in their embedded creation date.
  - The re-computed values match the paper. For example: MCP MAE 1,856.65 / 1,915.77 INR/MWh;
    annual earning 283.0 / 283.7 M NPR; Tables 11 and 13.
- **Market simulation:** re-running two cases (June without storage, June PSH) with
  `run_simulations.py` gives output files that are **byte-identical** to the validated results in
  `04_simulation_outputs`.

## Notes

- **ASSUME version:** the paper used a development build of ASSUME (0.6.1.dev205, git commit
  9d572b6f of github.com/assume-framework/assume). It is not on PyPI, so it is bundled as a wheel in
  `vendor/` (MIT licence in `vendor/ASSUME_LICENSE.txt`). The package versions in `environment.yml`
  are those with which the results in `04_simulation_outputs` were validated.
- **Database / Grafana:** the simulation scripts always write CSV files and can also store the results in a
  database: `--db local_db` (one SQLite file) or Grafana's database (`start_grafana.bat`, used automatically when it
  is running). See `grafana\README.md`.
- **Rewritten files:** running the examples rewrites their result files (CSV, figures, Excel) in
  place with the same values.
