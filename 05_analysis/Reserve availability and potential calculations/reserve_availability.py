"""Hours available for reserve and potential reserve revenue of the PSH and BESS (paper Table 13).

An hour counts as available for reserve when the plant is NOT DISCHARGING in the day-ahead market
(idle or charging), taken from the executed dispatch of the simulated January and June 2026 runs.
The available hours of the two months are scaled to a year of 345 operating days (x 345/61), and
valued at the reserve capacity charge for the rated power of 100 MW:

    available hours (month)  = number of 15-min blocks with power <= 0 x 0.25 h
    annual available hours   = 345/61 x (hours Jan + hours Jun)                          (h/yr)
    reserve revenue          = annual hours x 100 MW x 1,000 kWh/MWh x rate (NPR/kWh)    (NPR/yr)

    32 paisa/kWh = 0.32 NPR/kWh -> 100,000 kWh x 0.32 = NPR 32,000 per hour
    60 paisa/kWh = 0.60 NPR/kWh -> 100,000 kWh x 0.60 = NPR 60,000 per hour (NPR 600/MW per hour)

Stricter definition (paper text): an hour is counted only if, in addition, the stored energy
allows 100 MW to be delivered for one hour:

    deliverable energy = (SOC - SOC_min) x capacity x eta_dis >= 100 MWh

These figures are potential additional revenue; reserve activation is not modelled.
For reference the script also reports the "idle only" definitions (neither charging nor discharging).

Inputs (read in place, nothing is copied into this folder), inside the project folder:
  04_simulation_outputs/<case>_iex_dam/unit_dispatch.csv  executed power (MW, + discharge,
                                                                          - charge) and SOC per 15-min block
  03_simulation_runs/Heuristic_simulation/<case>/storage_units.csv             capacity, SOC_min, eta_dis

Usage:  python reserve_availability.py
Output (this folder): reserve_hours_monthly.csv, reserve_availability_annual.csv, table13_reserve.csv
"""

from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "04_simulation_outputs").is_dir())   # project folder
CASES_DIR = ROOT / "03_simulation_runs" / "Heuristic_simulation"
RESULTS = ROOT / "04_simulation_outputs"

DT = 0.25                    # h per block
TOL = 1e-6                   # MW, to treat tiny numerical values as zero
P_RESERVE_MW = 100           # reserve capacity offered = rated power
N_OP = 345 / (31 + 30)       # 61 simulated days -> 345 operating days per year
RATES_NPR_PER_KWH = {"32 paisa/kWh": 0.32, "60 paisa/kWh": 0.60}
MONTHS = {"Jan": ("2026-01-01", "2026-02-01"), "Jun": ("2026-06-01", "2026-07-01")}
PLANTS = {"PSH": "psh", "BESS": "bess"}

DEFINITIONS = {
    "not_discharging": "Not discharging (idle or charging)  [paper Table 13]",
    "not_discharging_soc": "Not discharging and >= 100 MWh deliverable  [paper text]",
    "idle": "Idle (neither charging nor discharging)",
    "idle_soc": "Idle and >= 100 MWh deliverable",
}


def monthly_hours(month: str, plant: str) -> dict:
    case = f"iex2026_{month.lower()}_{PLANTS[plant]}"
    st = pd.read_csv(CASES_DIR / case / "storage_units.csv").iloc[0]
    start, end = (pd.Timestamp(x) for x in MONTHS[month])
    slots = pd.date_range(start, end - pd.Timedelta("15min"), freq="15min")

    ud = pd.read_csv(RESULTS / f"{case}_iex_dam" / "unit_dispatch.csv", parse_dates=["time"])
    ud = ud[ud["unit"] == st["name"]].set_index("time").sort_index()
    ud = ud[~ud.index.duplicated(keep="last")].reindex(slots)
    power = ud["power"].fillna(0.0)
    soc = ud["soc"].astype(float)                    # SOC at the start of each block

    discharging = power > TOL
    charging = power < -TOL
    idle = ~discharging & ~charging
    not_dis = ~discharging
    deliverable = (soc - float(st["min_soc"])) * float(st["capacity"]) * float(st["efficiency_discharge"])
    can_deliver = deliverable >= P_RESERVE_MW * 1.0 - TOL      # 100 MW for 1 h = 100 MWh

    return {
        "blocks": len(slots),
        "discharging": discharging.sum() * DT,
        "charging": charging.sum() * DT,
        "idle": idle.sum() * DT,
        "not_discharging": not_dis.sum() * DT,
        "not_discharging_soc": (not_dis & can_deliver).sum() * DT,
        "idle_soc": (idle & can_deliver).sum() * DT,
    }


def main() -> None:
    monthly = pd.DataFrame({f"{p} {m}": monthly_hours(m, p) for m in MONTHS for p in PLANTS}).T
    monthly.index.name = "case"
    monthly.to_csv(HERE / "reserve_hours_monthly.csv")

    rows = []
    for plant in PLANTS:
        for key, label in DEFINITIONS.items():
            hours = N_OP * (monthly.loc[f"{plant} Jan", key] + monthly.loc[f"{plant} Jun", key])
            row = {"Technology": plant, "Definition": label, "Annual hours (h)": round(hours, 1)}
            for name, rate in RATES_NPR_PER_KWH.items():
                npr = hours * P_RESERVE_MW * 1000 * rate          # h x kW x NPR/kWh
                row[f"Revenue at {name} (NPR million)"] = round(npr / 1e6, 1)
            rows.append(row)
    annual = pd.DataFrame(rows)
    annual.to_csv(HERE / "reserve_availability_annual.csv", index=False)

    # paper Table 13 (not-discharging definition)
    t13 = annual[annual["Definition"] == DEFINITIONS["not_discharging"]].drop(columns="Definition")
    t13 = t13.rename(columns={"Annual hours (h)": "Hours available for reserve (h)"})
    t13["Hours available for reserve (h)"] = t13["Hours available for reserve (h)"].round(0).astype(int)
    t13.to_csv(HERE / "table13_reserve.csv", index=False)

    with pd.option_context("display.width", 200, "display.max_columns", 20, "display.max_colwidth", 60):
        print("Monthly hours (h)\n")
        print(monthly.to_string())
        print("\nAnnual hours (345 operating days) and potential reserve revenue\n")
        print(annual.to_string(index=False))
        print("\nTable 13\n")
        print(t13.to_string(index=False))


if __name__ == "__main__":
    main()
