# Monthly and annual operation and revenue of the PSH and BESS

This folder calculates:
- the monthly operation and revenue table of the paper (Table "discharge_comparison"),
- the annual earning and annual discharged energy (Table "arr" and Section 4).

Both use the validated simulation re-run of January and June 2026.

| File | What it does |
|---|---|
| `monthly_storage_metrics.py` | Monthly charged/discharged energy, revenue, cost, average prices, equivalent full cycles, end SOC, initial-SOC correction, adjusted net revenue |
| `monthly_storage_metrics.csv` | Output of the monthly script |
| `annual_storage_metrics.py` | Annual earning, annual discharge, revenue gap and share of the ARR recovered (uses the monthly script) |
| `annual_storage_metrics.csv` | Output of the annual script |
| `storage_revenue_calculation.xlsx` | The same calculation in Excel with live formulas (see "Excel workbook" below) |
| `make_calculation_excel.py` | Rebuilds `storage_revenue_calculation.xlsx` from the simulation results |

## How to run

Use the ASSUME Python environment (`conda activate assume_dmas`, or
`C:\Users\Ashmita\Desktop\claude\assume\.venv\Scripts\python.exe`). Only pandas and numpy are needed.
Open a terminal in this folder and run:

```
python monthly_storage_metrics.py
python annual_storage_metrics.py
```

## Input data (read in place, not copied)

The scripts do not copy any simulation files into this folder. They read the files where they are:

| Data | Location (inside `Desktop\market anlaysis`) |
|---|---|
| Simulated market clearing price (MCP) of each 15-min block | `04_simulation_outputs\<case>_iex_dam\market_meta.csv` (column `price`, INR/MWh) |
| Executed storage power and SOC of each block | `04_simulation_outputs\<case>_iex_dam\unit_dispatch.csv` (columns `power`, `soc`) |
| Storage parameters | `03_simulation_runs\New_simulation\<case>\storage_units.csv` |

The cases are `iex2026_jan_psh`, `iex2026_jan_bess`, `iex2026_jun_psh` and `iex2026_jun_bess`.

Storage parameters (from `storage_units.csv`):

| | PSH | BESS |
|---|---|---|
| Power (charge / discharge) | 100 / 100 MW | 100 / 100 MW |
| Energy capacity | 600 MWh | 400 MWh |
| Efficiency (charge / discharge) | 0.83 / 0.89 | 0.95 / 0.95 |
| SOC limits | 1 % – 100 % | 5 % – 95 % |
| Usable energy (SOC_max − SOC_min) × capacity | 594 MWh | 360 MWh |
| Initial SOC | 50 % | 50 % |

## Monthly calculation (`monthly_storage_metrics.py`)

The calculation covers the calendar month only: 1–31 January (2,976 blocks) and 1–30 June
(2,880 blocks), each block lasting Δt = 0.25 h. It uses the **executed** dispatch from
`unit_dispatch.csv`, which is what the plant actually did, not only the bids. Each block is priced at
the simulated MCP. Prices are converted with 1 INR = 1.6 NPR.

For each block b, with executed power P_b (MW; positive = discharging, negative = charging) and MCP λ_b:

| Quantity | Formula | Unit |
|---|---|---|
| Discharged energy in block | E_b^dis = max(P_b, 0) × Δt | MWh |
| Charged energy in block | E_b^ch = max(−P_b, 0) × Δt | MWh |
| **Charged energy** | E_ch = Σ_b E_b^ch | MWh |
| **Discharged energy** | E_dis = Σ_b E_b^dis | MWh |
| **Gross discharge revenue** | R = Σ_b E_b^dis × λ_b × 1.6 | million NPR |
| **Charging cost** | C = Σ_b E_b^ch × λ_b × 1.6 | million NPR |
| **Net revenue** (paper Eq. monthly_revenue) | N = R − C | million NPR |
| **Average purchase price** | C / E_ch | NPR/MWh |
| **Average selling price** | R / E_dis | NPR/MWh |
| **Equivalent full cycles** | E_dis / ((SOC_max − SOC_min) × capacity) | – |
| **SOC at end of month** | SOC at 00:00 of the first day after the month (1 Feb / 1 Jul) | % |
| **Initial-SOC correction** (paper Eq. initial_soc_correction) | ΔR = (SOC_end − SOC_start) × capacity × η_dis × mean(λ) × 1.6 | million NPR |
| **Adjusted net revenue** | N + ΔR | million NPR |

Why the initial-SOC correction is needed: each month starts with the store 50 % full, but ends at a
different SOC. When the store ends emptier than it started, part of the revenue came from energy
that was in the store at the start and was never bought in that month, so the correction is
negative. When it ends fuller, energy was bought that has not yet been sold, so the correction is
positive. The stored energy difference is valued at the discharge efficiency and the mean MCP of
the month.

### Results

| Quantity | PSH Jan | BESS Jan | PSH Jun | BESS Jun |
|---|---|---|---|---|
| Charged energy (MWh) | 4,101.8 | 4,695.0 | 8,138.9 | 4,436.9 |
| Discharged energy (MWh) | 3,291.7 | 4,352.0 | 6,005.5 | 3,863.9 |
| Gross discharge revenue (M NPR) | 31.75 | 41.51 | 63.03 | 40.76 |
| Charging cost (M NPR) | 14.55 | 16.66 | 28.21 | 15.65 |
| Net revenue (M NPR) | 17.20 | 24.85 | 34.82 | 25.11 |
| Average purchase price (NPR/MWh) | 3,547.5 | 3,547.5 | 3,466.3 | 3,528.2 |
| Average selling price (NPR/MWh) | 9,646.7 | 9,538.2 | 10,495.4 | 10,549.5 |
| Equivalent full cycles | 5.54 | 12.09 | 10.11 | 10.73 |
| SOC at end of month (%) | 1.0 | 19.8 | 51.3 | 86.9 |
| Initial-SOC correction (M NPR) | −2.03 | −0.89 | +0.05 | +1.09 |
| Adjusted net revenue (M NPR) | 15.17 | 23.97 | 34.87 | 26.19 |

Note: the exact end SOC of the BESS in June is 86.949 %, which rounds to **86.9 %**. A value of
87.0 % comes from rounding twice (86.949 → 86.95 → 87.0).

Example (PSH, January): net revenue = 31.75 − 14.55 = 17.20 M NPR. The PSH ended at 1.0 % SOC
instead of 50 %, so ΔR = (0.010 − 0.50) × 600 × 0.89 × mean MCP × 1.6 = −2.03 M NPR, and the adjusted
net revenue is 17.20 − 2.03 = 15.17 M NPR.

## Annual calculation (`annual_storage_metrics.py`)

Only January (31 days) and June (30 days) are simulated, 61 days in total. These two months are
scaled to a year of 345 operating days (365 days less 20 days of outage, as in the LCOS / ARR
assessment). This is paper Eq. net_annual_revenue:

```
N_op              = 345 / 61 = 5.656
Annual earning    = N_op × (adjusted net revenue Jan + adjusted net revenue Jun)     [M NPR/yr]
Annual discharge  = N_op × (discharged energy Jan + discharged energy Jun)           [GWh/yr]
Revenue gap       = ARR − annual earning                                             [M NPR/yr]
ARR recovered     = annual earning / ARR                                             [%]
```

The annual revenue requirement (ARR) = N_days × H × P × LCOS, with N_days = 345 days,
H = hours of full-power discharge per day and P = 100 MW = 10⁵ kW. As in the paper, the ARR is
rounded to whole million NPR:
- PSH: H = 6 h, LCOS 10.25 NPR/kWh, ARR = 2,121.75, rounded to 2,122 M NPR/yr.
- BESS: H = 4 h, LCOS 13.875 NPR/kWh (92.5 USD/MWh at 150 NPR/USD), ARR = 1,914.75, rounded to
  1,915 M NPR/yr.

The script uses the unrounded monthly values, so rounding in the monthly table does not affect the
annual results.

### Results

| Quantity | PSH | BESS |
|---|---|---|
| Adjusted net revenue Jan + Jun (M NPR) | 15.17 + 34.87 = 50.04 | 23.97 + 26.19 = 50.16 |
| Discharged energy Jan + Jun (MWh) | 3,291.7 + 6,005.5 = 9,297.2 | 4,352.0 + 3,863.9 = 8,215.9 |
| **Annual earning (M NPR/yr)** | **283.0** | **283.7** |
| **Annual discharge (GWh/yr)** | **52.6** | **46.5** |
| ARR (M NPR/yr) | 2,122.0 | 1,915.0 |
| Revenue gap (M NPR/yr) | 1,839.0 | 1,631.3 |
| ARR recovered (%) | 13.3 | 14.8 |

Example (PSH): annual earning = 5.656 × 50.04 = 283.0 M NPR/yr, and annual discharge =
5.656 × 9,297.2 MWh = 52,583 MWh, or 52.6 GWh/yr.

All values agree with `04_simulation_outputs\results_summary.md` and with the
paper. The one exception is the BESS end SOC in June, which is 86.9 % here (see the note above).

## Excel workbook (`storage_revenue_calculation.xlsx`)

The workbook does the same calculation with Excel formulas, so every step can be followed and
checked. If an input is changed, all results update.

| Sheet | Content |
|---|---|
| README | Description, data sources, formulas and colour code |
| Parameters | INR-to-NPR rate (1.6), block length (0.25 h), 345 operating days, 61 simulated days, N_op = 345/61, storage parameters, usable energy, and the ARR inputs and formula |
| Monthly | The monthly table, linked to the block sheets |
| Annual | Annual earning, annual discharge, ARR, revenue gap and ARR recovered |
| PSH_Jan, BESS_Jan, PSH_Jun, BESS_Jun | Every 15-min block of the month: MCP, executed power and SOC (input data), and the block's discharged/charged energy, revenue and cost (formulas). The month totals, mean MCP and start/end SOC are summed at the top |

Colour code: blue = input data or assumption, black = formula, green = link to another sheet,
yellow fill = key result.

The block sheets contain the price, power and SOC columns taken from the simulation results (the
simulation files themselves are not copied). The end-of-month SOC is entered as a value in each
block sheet's summary, because it is the SOC at 00:00 on 1 Feb / 1 Jul, outside the month. Its
cell comment names the source.

The workbook was recalculated in Excel. It has no formula errors and gives the same values as the
two Python scripts.

To rebuild the workbook, for example after a new simulation run:

```
python make_calculation_excel.py
```

The script needs pandas and openpyxl (`pip install openpyxl` if openpyxl is missing). The new file
has formulas but no stored values: open it in Excel, which calculates them, and save it once.
