# Input sources (state of 2026-12-12)

Original files come from the read-only backup
`C:\Users\Ashmita\Desktop\market anlaysis_BACKUP_2026-12-12` (never modified).
The unpadded copies and the preparation script are in `C:\Users\Ashmita\Desktop\claude\IEX_rerun_2026`
(`inputs\` and `scripts\prepare_inputs.py`).

md5 values are the first 8 characters. "Padded" files in the case folders have 8 extra slots before
the month (22:00–23:45 the day before, copied from day 1) and extra slots after it, so ASSUME can load
them; their md5 therefore differs from the source file. The padded slots are never delivered.

## Files used in the case folders

| File | January (jan_nostorage, jan_psh, jan_bess) | June (jun_nostorage, jun_psh, jun_bess) |
|---|---|---|
| powerplant_units.csv | June fleet 7de4c2c5 (43 units, 25,867 MW), the same fleet in both months (decision "1a") | 7de4c2c5, from `Market modelling IEX (review)\inputs\June_2026` |
| demand_units.csv | 128ad243, from `inputs\jan_2026` (10 blocks) | f733d467, from `inputs\June_2026` (10 blocks) |
| demand_df.csv | **d2eab05e** (padded: 67628a51), from `Electricity Market\Assume toolbox\IEX_Indian Market Modelling\Simulation_files_used in paper\old simulations\Project B\inputs\example_01c`; matches the scraped IEX January aggregate demand curve exactly | 48976adb (padded: a73f2a10), from `inputs\June_2026`; matches the scraped IEX June demand curve exactly |
| availability_df.csv | 8b5c2edf (padded: 94248064), from `inputs\jan_2026`; matches the ICED workbooks (`Daily_Wind_Generation.xlsx`, `Daily_Biomass_Generation.xlsx`) | same source file (padded: 72f7621f) |
| fuel_prices_df.csv | cf39b845 | cf39b845 |
| forecasts_df.csv (storage cases) | simulated MCP of `iex2026_jan_nostorage` (made by `make_forecasts.py`, decision "2b") | simulated MCP of `iex2026_jun_nostorage` |
| forecasts_df_actual_mcp.csv (storage cases; not used by the simulation) | actual IEX MCP, `Day_Ahead_Market_Simulation_in_Assume-main\...\inputs\Jan actual MCP and MCV.csv` (mean 3,864.46 INR/MWh) | `June actual MCP and MCV.csv` (mean 5,168.22 INR/MWh) |
| storage_units.csv | see below | see below |
| config.yaml | written by `prepare_inputs.py` (see below) | same |

### Replaced January demand file
The January demand file of the original runs, `inputs\jan_2026\demand_df.csv` (cf39d5cf), does **not**
match the IEX demand curve (correlation 0.68, about 3,000 MW less demand on average) and gave a
January price correlation of only r = 0.14. It was replaced on 2026-12-12 by the Project B file above
(r = 0.537). The wrong file is kept as
`C:\Users\Ashmita\Desktop\claude\IEX_rerun_2026\inputs\jan_2026_*\demand_df_original_WRONG_cf39d5cf.csv`.

## Storage units (as in the paper)

| Unit | Strategy | P charge / discharge | η charge / discharge | SOC min–max | Capacity | Initial SOC |
|---|---|---|---|---|---|---|
| PSH (`Storage Nepal`) | storage_energy_heuristic_safe | 100 / 100 MW | 0.83 / 0.89 (round trip 73.9 %) | 0.01–1.00 | 600 MWh | 0.5 |
| BESS (`BESS Nepal`) | storage_energy_heuristic_safe | 100 / 100 MW | 0.95 / 0.95 (round trip 90.25 %) | 0.05–0.95 | 400 MWh | 0.5 |

`storage_energy_heuristic_safe` is defined in `soc_safe_storage.py` (the same price rule as ASSUME's
`storage_energy_heuristic_flexable`, with bids limited by the projected state of charge).

## config.yaml
- Market opens at 22:00 the day before, closes 2 h later, delivers 96 × 15-min blocks 00:00–23:45,
  so every day of the month is simulated (the original configs started at 02:00 and dropped the last day).
- Price band 1–10,000 INR/MWh, pay-as-clear, study case `iex_dam`.
- The originals are kept as `config_original.yaml` in `IEX_rerun_2026\inputs\`.

## Data used outside the case folders
- IEX aggregate demand/supply curves (scraped), used to check the demand files:
  `Electricity Market\scraped data\IEX_demand_supply_jan_1 to jan _31.csv` and
  `Day_Ahead_Market_Simulation_in_Assume-main\...\IEX_scraping\iex_demand_supply_jun_1_to_31_2026.csv`.
- ARR (2,122 / 1,915 million NPR) and 345 operating days: from the paper's LCOS assessment.
