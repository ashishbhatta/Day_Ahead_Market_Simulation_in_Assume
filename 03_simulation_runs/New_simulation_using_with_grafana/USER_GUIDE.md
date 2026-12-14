# User guide: IEX storage simulation (New_simulation_using_old_code folder)

This guide explains, step by step, how to run the simulations in this folder and what every
Python file and function does. No programming experience is needed to run them: you only type
the commands shown in the grey boxes.

---

## 1. What this folder does, in one paragraph

We simulate the Indian Energy Exchange (IEX) day-ahead market for **January 2026** and
**June 2026** with the ASSUME toolbox. Every day the market is split into 96 blocks of 15 minutes.
Power plants offer electricity, demand blocks buy it, and the market finds the price (MCP) in
each block. We then add one storage plant from Nepal — either a **pumped storage plant (PSH)** or
a **battery (BESS)** — that buys electricity when it is cheap (charging) and sells it when it is
expensive (discharging). The scripts calculate how much money the storage plant earns, check
that the results are physically correct, and scale the two months up to a full year.

---

## 2. Before you start (one-time setup)

You need the Anaconda environment **`assume_dmas`**. It is already installed on this computer and
uses the ASSUME code in `C:\Users\Ashmita\Desktop\claude\assume`.

Every time you want to run something:

1. Open the Windows Start menu and start **Anaconda Prompt**.
2. Type these two lines (press Enter after each):

```
conda activate assume_dmas
cd C:\Users\Ashmita\Desktop\New_simulation_using_old_code
```

The start of the line should now show `(assume_dmas)`. You are ready.

> **Tip:** if you see `ModuleNotFoundError: No module named 'assume'` or `... 'mango'`, you forgot
> `conda activate assume_dmas`, or you activated another environment.

---

## 3. Folder map

```
New_simulation_using_old_code
│
├── iex2026_jan_nostorage\   January market WITHOUT storage   (input files)
├── iex2026_jun_nostorage\   June market WITHOUT storage      (input files)
├── iex2026_jan_psh\         January market + PSH             (input files)
├── iex2026_jan_bess\        January market + BESS            (input files)
├── iex2026_jun_psh\         June market + PSH                (input files)
├── iex2026_jun_bess\        June market + BESS               (input files)
│
├── run_simulations.py       runs ASSUME for one or more of the folders above
├── soc_safe_storage.py      the storage plant's bidding rule (used by run_simulations.py)
├── make_forecasts.py        builds the storage plant's price forecast
├── validate_results.py      checks the results and makes the results tables
├── actual_price_arbitrage.py  same strategy on the real IEX prices (Reviewer 3, Comment 1)
├── plot_figures.py          draws the 12 result figures of the paper (section 7c)
│
├── outputs\                 everything ASSUME writes + the results tables
│   └── local_db\            the SQLite database (only if you use --db local_db)
├── monte_carlo\             the ±5 % forecast-error Monte Carlo analysis
├── fleet_tests\             earlier experiments with different power plant fleets (optional)
│
├── README.md                short technical notes
├── SOURCES.md               where every input file came from
└── USER_GUIDE.md            this file
```

A "case" is one of the six `iex2026_...` folders. Each case is one simulation.

---

## 4. The input files (inside every case folder)

| File | What it contains |
|---|---|
| `config.yaml` | Settings of the simulation: start and end date, 15-minute blocks, price limits (1–10,000 INR/MWh), market rules (pay-as-clear). |
| `powerplant_units.csv` | One row per power plant group: name, technology (coal, solar, hydro…), maximum power (MW), efficiency, extra cost. |
| `fuel_prices_df.csv` | Fuel prices (coal, gas, biomass…) used to calculate each plant's cost. |
| `availability_df.csv` | For every 15-minute block, the share (0 to 1) of wind, solar, hydro and biomass capacity that is available. |
| `demand_units.csv` | The 10 demand blocks and the price each block is willing to pay (1,000, 2,000 … 10,000 INR/MWh). |
| `demand_df.csv` | For every 15-minute block, how many MW each of the 10 demand blocks wants to buy (from the IEX demand curve). |
| `storage_units.csv` | *(storage cases only)* The storage plant: power (100 MW), capacity (600 or 400 MWh), charging/discharging efficiency, minimum/maximum SOC, starting SOC (50 %). |
| `forecasts_df.csv` | *(storage cases only)* The price forecast the storage plant uses to decide when to buy and sell. Made by `make_forecasts.py`. |
| `forecasts_df_actual_mcp.csv` | *(storage cases only)* The real IEX prices, kept for comparison. Not used in the simulation. |

> The files start at 22:00 on the day before the month and end one day after the month. This
> padding is needed because the market for 1 January is held on the evening of 31 December.
> Results are always calculated for the calendar month only.

**Want to change the storage plant?** Open `storage_units.csv` in Excel or Notepad and change
the numbers (for example `capacity` or `efficiency_charge`). Save it as CSV. Then rerun that case
(section 5, steps 3–4).

---

## 5. How to run everything, step by step

Always run the steps **in this order**. Each storage run takes about one minute.

**Step 1 – Markets without storage** (these give the simulated market prices)

```
python run_simulations.py iex2026_jan_nostorage
python run_simulations.py iex2026_jun_nostorage
```

**Step 2 – Make the storage plant's price forecast** from the prices of step 1

```
python make_forecasts.py
```

**Step 3 – Markets with storage** (one command at a time)

```
python run_simulations.py iex2026_jan_psh
python run_simulations.py iex2026_jan_bess
python run_simulations.py iex2026_jun_psh
python run_simulations.py iex2026_jun_bess
```

**Step 4 – Check the results and make the tables**

```
python validate_results.py
```

The tables are printed on screen and saved in `outputs\` (see section 7).

> **When do I need to repeat which step?**
> - Changed something about the storage plant only → steps 3 and 4.
> - Changed power plants, demand, availability or fuel prices → change them in **all** folders of
>   that month (nostorage, psh, bess), then steps 1, 2, 3 and 4.
>
> **Why one command at a time?** Running several cases in one command can use up all of the
> computer's memory. Running them one by one is safe.

---

## 6. What each Python file and function does

### 6.1 `run_simulations.py` — runs ASSUME

**How to use:** `python run_simulations.py <case name>` (optionally add `--db local_db` or `--db timescale`)
(Without a case name it runs all six cases one after the other — not recommended, see above.)

| Part | What it does |
|---|---|
| `NOSTORAGE`, `STORAGE`, `CASES` | Lists of the allowed case names. If you type a name that is not in the list, the script stops and shows the allowed names. |
| `DATA_FORMAT` | Where results are stored: `"csv"` (default), `"local_db"` or `"timescale"`. Change it at the top of the file, or use `--db` on the command line (see section 6.1a). |
| `database_uri(data_format)` | Turns the chosen format into a database address for ASSUME: nothing for `csv`, the file `outputs\local_db\assume_db.db` for `local_db`, or the TimescaleDB server on this computer for `timescale`. For `timescale` it first checks that the database is running and, if not, stops with instructions. |
| `run(case, data_format)` | Runs one simulation: (1) creates an ASSUME "world" with the chosen database, (2) tells ASSUME about our storage bidding rule `storage_energy_heuristic_safe` (from `soc_safe_storage.py`), (3) loads the input files of the case folder, (4) runs the market day by day, (5) writes the results to `outputs\<case>_iex_dam\` and, if chosen, to the database. |

### 6.1a Storing results in a database (optional)

The CSV files in `outputs\` are **always** written, because `make_forecasts.py` and
`validate_results.py` read them. A database is only an extra copy, useful for looking at results
in Grafana or with SQL.

| Option | Command | Where the results go | Needs |
|---|---|---|---|
| CSV only (default) | `python run_simulations.py iex2026_jan_psh` | `outputs\<case>_iex_dam\*.csv` | nothing |
| Local database | `python run_simulations.py iex2026_jan_psh --db local_db` | CSV files + `outputs\local_db\assume_db.db` (SQLite, one file) | nothing |
| TimescaleDB + Grafana | `python run_simulations.py iex2026_jan_psh --db timescale` | CSV files + the TimescaleDB database; charts at http://localhost:3000 | Docker Desktop running |

To make one option the default, open `run_simulations.py` and change the line
`DATA_FORMAT = "csv"` to `DATA_FORMAT = "local_db"` or `DATA_FORMAT = "timescale"`.

**Using TimescaleDB (step by step):**

Docker is **not** part of the conda environment. Docker Desktop is a separate program that runs the
database (container `assume_db`) and Grafana (container `assume_grafana`); `assume_dmas` only
connects to it. On this computer both containers are already set up (tested 2026-12-12: a run with
`--db timescale` stored all results, and the CSV files were identical to a CSV-only run).

1. Start **Docker Desktop** from the Start menu and wait until it says it is running. The two
   containers start by themselves (they are set to restart automatically).
   To check, type `docker ps`: you should see `assume_db` and `assume_grafana` with status `Up`.
2. Only if they are **not** listed, start them in Anaconda Prompt:
   ```
   cd C:\Users\Ashmita\Desktop\claude\assume
   docker compose up -d
   ```
   (On a new computer the first start downloads the images, which takes a few minutes.)
3. Go back and run the case:
   ```
   cd C:\Users\Ashmita\Desktop\New_simulation_using_old_code
   python run_simulations.py iex2026_jan_psh --db timescale
   ```
4. Open http://localhost:3000 in a browser (user `assume`, password `assume`). The simulation is
   called `iex2026_jan_psh_iex_dam`.
5. You do not need to stop anything. To free memory: `cd C:\Users\Ashmita\Desktop\claude\assume`
   and `docker compose down` (stored results are kept and come back with `docker compose up -d`).

**Do I need Docker to see the results?** No. The CSV files (open them in Excel) and the local
database work without Docker. Docker is only needed for the Grafana charts.

**Good to know:**
- Running the same case again replaces that case's old results in the database; other cases stay.
- The local database file grows by about 70 MB per case. Delete `outputs\local_db\assume_db.db` to start empty.
- If you see `TimescaleDB is not reachable on localhost:5432`, Docker Desktop or the containers are not running (steps 1–2).

### 6.2 `soc_safe_storage.py` — the storage plant's bidding rule

This file is not run directly; `run_simulations.py` uses it.

**The rule (same as in the paper):** for each 15-minute block, the plant compares the forecast
price of that block with the average forecast price of the 12 hours before and 12 hours after it.
- Price **above** average → offer to **sell** (discharge), asking at least *average ÷ η_discharge*.
- Price **below** average → offer to **buy** (charge), paying at most *average × η_charge*.
- Price equal to average → do nothing.

**What makes it "safe":** the plant only offers to sell energy that it really has, and only
offers to buy energy that it really has room for, whatever the market accepts. This fixed the
error found by the reviewers (the old strategy sold energy it did not have).

| Function | What it does |
|---|---|
| `StorageEnergyHeuristicSafeStrategy` | The bidding strategy (a "class"). ASSUME calls it once per day, at 22:00, to get the plant's 96 bids for the next day. |
| `__init__` | Sets up the strategy. Reads the look-ahead/look-back window (12 hours). |
| `calculate_bids(...)` | Makes the 96 bids for the next day. First it asks `projected_soc` how full the plant will be at midnight. Then it goes through the 96 blocks, decides sell / buy / nothing with the rule above, and sizes each bid so that the SOC can never go below the minimum or above the maximum. It keeps two running SOC values: `soc_low` (as if only the sell bids are accepted) and `soc_high` (as if only the buy bids are accepted). Bids smaller than 0.1 MW are skipped (IEX minimum). |
| `projected_soc(unit, until)` | Calculates how full the plant will be at a given time, by replaying all dispatch already decided, starting from the initial SOC. This is needed because ASSUME itself does not yet know tomorrow's starting SOC when the bids are made. |

### 6.3 `make_forecasts.py` — builds the price forecast

**How to use:** `python make_forecasts.py` (after step 1)

| Function | What it does |
|---|---|
| `main()` | For January and June: reads the simulated prices of the no-storage run (`outputs\iex2026_<month>_nostorage_iex_dam\market_meta.csv`) and writes them as `forecasts_df.csv` into the PSH and BESS folders of that month. The first time, it renames the old forecast (real IEX prices) to `forecasts_df_actual_mcp.csv` so it is not lost. The padded hours outside the month get the nearest simulated price. Prints the average forecast price of each month. |

**Why:** the storage plant forecasts the market it actually trades in.

### 6.4 `validate_results.py` — checks and results tables

**How to use:** `python validate_results.py` (after step 3)

Everything is calculated from the energy the plant **really delivered** (`unit_dispatch.csv`),
for the calendar month only, at the simulated market price.

| Part | What it does |
|---|---|
| Settings at the top | `NPR_PER_INR = 1.6` (currency), `PRICE_CAP_INR = 10,000`, `OPERATING_DAYS = 345` and `N_OP = 345/61` (annual scaling factor, see note below), `ARR_M_NPR` (annual revenue requirement: PSH 2,122, BESS 1,915 million NPR), `TOL_MWH = 0.5` (tolerance for the checks). |
| `analyse(month, plant)` | Calculates everything for one case: charged and discharged energy (MWh), gross revenue, charging cost, net revenue (million NPR), average buying and selling price (NPR/MWh), equivalent full cycles, SOC at start and end of the month, initial-SOC correction and adjusted net revenue. Then runs the five checks below. |
| `main()` | Runs `analyse` for all four storage cases, saves the table, and calculates the annual earning, revenue gap and optimal bound (÷0.85) for PSH and BESS. |

**The five checks (all must say `True`):**

| Check | Meaning |
|---|---|
| `check_no_missing_slots` | Every 15-minute block of the month has a price and a dispatch value. |
| `check_soc_within_limits` | The plant never goes below its minimum or above its maximum SOC. |
| `check_energy_balance_closes` | Energy in × η_charge − energy out ÷ η_discharge = change in stored energy. |
| `check_accepted_equals_executed` | The volume the market accepted = the volume the plant actually delivered. |
| `check_below_price_cap_bound` | Net revenue ≤ discharged energy × price cap (the reviewers' check). |

> **Note on the annual factor:** the annual earning is the average daily revenue of the 61 simulated
> days (31 in January + 30 in June) multiplied by 345 operating days per year (365 days less 20 days
> of outage, the same as in the LCOS / ARR calculation): annual = 345/61 × (January + June) ≈ 5.656 ×
> (January + June). To use another number of operating days, change `OPERATING_DAYS` at the top of
> `validate_results.py` and `monte_carlo\summarize_mc.py`.

---

## 7. The output files

### 7.1 Files written by ASSUME — `outputs\<case>_iex_dam\`

| File | What it contains |
|---|---|
| `market_meta.csv` | The market price (column `price`, INR/MWh) and traded volume of every 15-minute block. |
| `market_orders.csv` | Every bid of every unit and how much of it was accepted (`accepted_volume`). |
| `unit_dispatch.csv` | What every unit actually did in every block (`power`, MW; positive = selling/discharging, negative = buying/charging) and, for storage, the SOC. |
| `market_dispatch.csv`, `power_plant_meta.csv`, `storage_meta.csv`, `demand_meta.csv` | Extra information about the units, normally not needed. |

> **Warning:** some output folders also contain `market_order_analysis.py` and `summary.txt`.
> These come from the **old** workflow. They calculate revenue from *accepted* bids over the whole
> padded period (not the calendar month), which is the method that caused the reviewers' error.
> **Do not use them for the paper.** Use `validate_results.py`.

### 7.2 Results tables — `outputs\`

| File | What it contains |
|---|---|
| `results_summary.csv` | One column per storage case, one row per quantity (energies, revenues, prices, cycles, SOC, checks). Open in Excel. |
| `results_summary.md` | The same table plus the annual table, as plain text. |
| `annual_summary.csv` | Annual earning (345 operating days), ARR, revenue gap and optimal bound for PSH and BESS. |
| `actual_price_comparison.csv` | Made by `actual_price_arbitrage.py`: simulated market vs real IEX prices, side by side (section 7b). |
| `figures\` | Made by `plot_figures.py`: the 12 result figures of the paper, as PDF and PNG (section 7c). |

---

## 7b. Strategy on actual IEX prices — `actual_price_arbitrage.py`

**How to use:** `python actual_price_arbitrage.py` (after section 5). Answers Reviewer 3, Comment 1.

The storage plant uses the same bidding rule, but with the **real** IEX prices: it knows them in
advance, a bid is accepted if the real price is good enough, and it is paid the real price. The
result is compared with the simulated market and saved in `outputs\actual_price_comparison.csv`.

| Function | What it does |
|---|---|
| `price_taker(case, actual_padded)` | Makes the daily bids with the real prices as forecast, accepts a sell bid when the real price ≥ bid price and a buy bid when the real price ≤ bid price, moves the SOC, and calculates energies, revenues, average prices and equivalent full cycles. |
| `daily_spread(s)` | Average difference between the highest and lowest price of each day. |
| `main()` | Runs the four cases, puts the simulated and real-price results side by side, prints the annual figures (345 operating days) and saves the table. |

---

## 7c. Figures for the paper — `plot_figures.py`

**How to use** (after section 5, all six cases run):

```
python plot_figures.py
```

This draws 14 figure files into `outputs\figures\` (each as PDF for the paper and PNG to look at).
To also put them straight into the paper's `images` folder:

```
python plot_figures.py --copy-to "C:\Users\Ashmita\Desktop\claude\review round 2\Evaluation_of_a_Energy_Storage_Plant_Participating_in_IEX_Day_Ahead_Market_Using_Agent_Based_Modeling (1)\images"
```

The files get the same names as in `Electricity.tex`, so the paper picks them up without any change.
Before overwriting, the old files are moved to `images\old_<today's date>\` (only the first time that day).

> **Environment:** this script needs `matplotlib`, which is not installed in `assume_dmas`. Either run
> it in the Anaconda **base** environment (`conda activate base`, it has pandas and matplotlib), or
> install it once in `assume_dmas` with `conda install matplotlib`.

| Figure file | What it shows |
|---|---|
| `MCP_Jan.pdf`, `MCP_June.pdf` | Simulated (no-storage run) vs actual price for one week (14–20 January, 14–20 June). |
| `MCV_January.pdf`, `MCV_June.pdf` | Simulated vs actual cleared volume, same weeks. |
| `Price_Duration_Curve_January_2026.pdf`, `..._June_2026.pdf` | All prices of the month sorted from highest to lowest, simulated vs actual. |
| `Actual_dispatch_PSH_Jan.pdf` (and `_June`, `BESS_4hr_Jan`, `BESS_4hr_June`) | The storage plant's power in every 15-min block (positive = discharging, negative = charging). |
| `SOC_PSH_Jan.pdf` (and `_June`, `BESS_4hr_Jan`, `BESS_4hr_June`) | The state of charge through the month, with the SOC limits as dashed lines. |

| Function | What it does |
|---|---|
| `month_slots(m)` | All 15-minute blocks of the calendar month. |
| `simulated_market(m)` | Reads the simulated price and volume of the no-storage run. |
| `actual_market(m)` | Reads the real IEX price and volume (from the backup folder). |
| `storage_dispatch(m, plant)` | Reads the storage plant's power and SOC, and its SOC limits. |
| `fig_week(...)` | Draws a one-week comparison (price or volume). The week is set in `WEEKS` at the top. |
| `fig_duration(...)` | Draws a price-duration curve. |
| `fig_storage(m, plant)` | Draws the dispatch figure and the SOC figure of one plant and month. |
| `save(fig, name)` | Saves a figure as PDF and PNG in `outputs\figures\`. |
| `copy_to(images)` | Backs up the old figures and copies the new PDFs into the paper's images folder. |

**To change the look:** colours are `SIM_COLOR` and `ACT_COLOR`, fonts and sizes are in
`plt.rcParams.update(...)`, and the figure sizes are in `wide_axes()` (`figsize=(7, 2.3)`, in inches, full text width) and
`half_axes()` (`figsize=(4.0, 2.9)`, for the two price-duration curves placed side by side). A smaller
figure size makes the text look bigger in the paper.

---

## 8. Monte Carlo (±5 % forecast error) — `monte_carlo\`

**Idea:** the storage plant never knows the price exactly. We add a random error of up to ±5 % to
its forecast in every block and repeat the month 10,000 times, to see how much the revenue
changes.

**Why not ASSUME?** One ASSUME run takes about a minute; 40,000 runs would take weeks. We built
a fast copy ("replica") of the same market and storage rule that takes 0.25 seconds per run, and
checked that it gives exactly the same results as ASSUME.

**How to run** (in Anaconda Prompt, after section 5 is done):

```
cd C:\Users\Ashmita\Desktop\New_simulation_using_old_code\monte_carlo
python check_replica.py
python run_mc.py iex2026_jan_psh iex2026_jan_bess iex2026_jun_psh iex2026_jun_bess --n 10000
python summarize_mc.py
```

10,000 runs take about 40–70 minutes per case. You can close the window and run the same
`run_mc.py` command again later: it continues where it stopped. To start completely fresh,
first delete the files in `monte_carlo\results\`.

### 8.1 `fast_storage_market.py` — the fast replica

| Function | What it does |
|---|---|
| `Case` | A container holding everything about one case (prices, volumes, storage parameters, forecast). |
| `load_case(case_dir)` | Reads the input files of a case folder (power plants, fuel prices, availability, demand, storage, forecast) and calculates each power plant's cost (extra cost + fuel price ÷ efficiency). |
| `clear(supply, demand, rng)` | Clears the market for one 15-minute block exactly as ASSUME does: sorts sellers from cheapest and buyers from highest price, matches them, and sets the price to the most expensive accepted seller. Returns the price and the accepted volumes. |
| `window_means(index, values)` | For every block, the average forecast price over 12 hours before and after (used by the bidding rule). |
| `simulate(case, forecast, seed)` | Simulates the whole month: each day, makes the storage plant's bids with the same rule as `soc_safe_storage.py`, clears all 96 blocks, and moves the SOC. Returns the results via `summarize`. |
| `summarize(case, price, power, soc_end)` | Turns the price and dispatch of the month into charged/discharged energy, gross revenue, cost, net revenue, adjusted net revenue, end SOC and average price. |
| `perturb(forecast, rng, pct)` | Adds the forecast error: multiplies each block's forecast by a random number between 0.95 and 1.05, and keeps it within 1–10,000 INR/MWh. |

### 8.2 The other Monte Carlo scripts

| Script / function | How to use | What it does |
|---|---|---|
| `check_replica.py` | `python check_replica.py` | Runs the replica once for every case without forecast error and puts its results next to the ASSUME results. The numbers must be the same. Saves `replica_check.csv`. |
| `spot_check_assume.py` → `main(case, seed)` | `python spot_check_assume.py iex2026_jan_psh 101` | Makes one noisy forecast, runs it in **full ASSUME** and in the replica, and prints both results side by side. A second proof that the replica is correct. Takes about a minute. |
| `run_mc.py` → `run_case(case, n, pct)` | `python run_mc.py <cases> --n 10000 --pct 0.05` | Runs `n` replications of a case, each with a different random forecast error (seed 1,000,000 + run number, so results can be repeated exactly). Saves every 250 runs to `results\<case>.csv` and continues from there if restarted. `--pct 0.10` would test ±10 %. |
| `summarize_mc.py` → `stats(x, base)` | (used by `main`) | Mean, standard deviation, 5th and 95th percentile, and change compared with the perfect-forecast run. |
| `summarize_mc.py` → `main()` | `python summarize_mc.py` | Makes the monthly table (`results\mc_summary.csv`) and the annual table (`results\mc_annual.csv`; January run 1 is paired with June run 1, and so on). Uses 345 operating days, like `validate_results.py`. |

---

## 9. `fleet_tests\` — optional experiments

These were used to test whether other power plant fleets give a better match with real January
prices. **They are not needed for the paper results.**

| Script / function | What it does |
|---|---|
| `fleet_test.py` → `run(folder)` | `python fleet_test.py C_june_7de4c2c5` runs a January no-storage market with the fleet in that sub-folder. |
| `fleet_test.py` → `score()` | `python fleet_test.py --score` compares every fleet's simulated prices with real IEX prices (mean, MAE, RMSE, correlation r, daily spread) and saves `fleet_scores.csv`. |
| `fast_clearing.py` → `load`, `clear_slot`, `simulate`, `score` | A fast copy of the no-storage market: loads a fleet, clears each block, and scores against real prices. |
| `calibrate.py` | Tries scaling each technology's capacity up and down to make the average error (MAE) as small as possible. |
| `calibrate_r.py` | Same, but tries to make the correlation r as high as possible. |

---

## 10. Common problems

| Problem | Solution |
|---|---|
| `No module named 'assume'` or `'mango'` | Run `conda activate assume_dmas` first. |
| `No module named 'matplotlib'` (plot_figures.py) | Run it in the base environment (`conda activate base`) or install with `conda install matplotlib`. |
| `TimescaleDB is not reachable on localhost:5432` | Start Docker Desktop, then `docker compose up -d` in `C:\Users\Ashmita\Desktop\claude\assume` (section 6.1a), or use `--db local_db`. |
| `unknown case(s)` | Check the spelling of the case name, e.g. `iex2026_jan_psh`. |
| `FileNotFoundError ... nostorage_iex_dam\market_meta.csv` when running `make_forecasts.py` | Run step 1 first. |
| `skipping iex2026_..._psh` in `validate_results.py` | That storage case has not been run yet (step 3). |
| A check says `False` | Something in the inputs changed. Check the storage numbers in `storage_units.csv` (e.g. min_soc smaller than max_soc) and rerun steps 3–4. |
| The computer becomes very slow or the window closes | Too little memory. Close other programs and run only one case per command. |
| Results changed after editing a CSV in Excel | Excel may change the date format. Save as "CSV UTF-8" and check that dates still look like `2026-01-01 00:00:00`. |

---

## 11. Small glossary

| Term | Meaning |
|---|---|
| MCP | Market clearing price: the price everyone gets/pays in a 15-minute block (INR/MWh; × 1.6 = NPR/MWh). |
| SOC | State of charge: how full the storage is, as a share of its capacity (0.5 = 50 %). |
| η (eta) | Efficiency. η_charge = share of bought energy that gets stored; η_discharge = share of stored energy that gets sold. |
| Equivalent full cycles | Discharged energy ÷ usable capacity: how many times the plant was "fully emptied" in the month. |
| Initial-SOC correction | The plant starts the month 50 % full for free. This correction removes the value of that free energy (or adds the value of energy left at the end), so months can be compared fairly. |
| ARR | Annual revenue requirement: what the plant must earn per year to pay back its cost. |
| Pay-as-clear | Every accepted seller gets the same price: that of the most expensive accepted seller. |
| Monte Carlo | Repeating a simulation many times with random changes to see how much the result varies. |

---

## 12. Current results (runs of 2026-12-12, for quick reference)

All five checks pass for all four storage cases. Money in million NPR, prices in NPR/MWh,
annual values for 345 operating days.

**Market validation** (no-storage runs vs real IEX prices, INR/MWh):

| | Simulated mean | Real mean | MAE | RMSE | r | Daily spread simulated / real |
|---|---|---|---|---|---|---|
| January | 4,850.99 | 3,864.46 | 1,856.65 | 2,260.67 | 0.537 | 5,423.0 / 6,739.9 |
| June | 4,835.79 | 5,168.22 | 1,915.77 | 2,349.29 | 0.769 | 5,944.2 / 8,819.0 |

**Monthly results** (`outputs\results_summary.csv`):

| | PSH Jan | BESS Jan | PSH Jun | BESS Jun |
|---|---|---|---|---|
| Charged / discharged (MWh) | 4,101.8 / 3,291.7 | 4,695.0 / 4,352.0 | 8,138.9 / 6,005.5 | 4,436.9 / 3,863.9 |
| Gross revenue / charging cost | 31.75 / 14.55 | 41.51 / 16.66 | 63.03 / 28.21 | 40.76 / 15.65 |
| Net revenue | 17.20 | 24.85 | 34.82 | 25.11 |
| Avg. buy / sell price | 3,547.5 / 9,646.7 | 3,547.5 / 9,538.2 | 3,466.3 / 10,495.4 | 3,528.2 / 10,549.5 |
| Equivalent full cycles | 5.54 | 12.09 | 10.11 | 10.73 |
| End SOC | 1.0 % | 19.8 % | 51.3 % | 87.0 % |
| Adjusted net revenue | 15.17 | 23.97 | 34.87 | 26.19 |

**Annual** (`outputs\annual_summary.csv`, `monte_carlo\results\mc_annual.csv`, `outputs\actual_price_comparison.csv`):

| | PSH | BESS |
|---|---|---|
| Annual earning, simulated market | 283.0 | 283.7 |
| ARR / revenue gap | 2,122 / 1,839.0 | 1,915 / 1,631.3 |
| Optimal bound (÷0.85) / remaining gap | 333.0 / 1,789.0 | 333.8 / 1,581.2 |
| Monte Carlo ±5 % forecast error: mean (sd) | 284.5 (1.1) | 281.0 (1.2) |
| Monte Carlo 5th–95th percentile | 282.6–286.2 | 278.9–282.9 |
| Same strategy on real IEX prices | 561.6 (+98.4 %) | 387.2 (+36.5 %) |
| Revenue gap with real IEX prices | 1,560.4 | 1,527.8 |

If you rerun anything, the files named above are updated; the numbers in this section are not.
