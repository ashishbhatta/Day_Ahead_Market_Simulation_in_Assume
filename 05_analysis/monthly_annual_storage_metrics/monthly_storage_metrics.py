"""Monthly charged / discharged energy, revenue, average prices and equivalent full cycles
of the PSH and BESS in the IEX day-ahead market (January and June 2026).

Nothing is copied into this folder: the inputs are read where they are.
  - simulation results : 04_simulation_outputs/<case>_iex_dam/
        market_meta.csv    simulated MCP of every 15-min block      (INR/MWh)
        unit_dispatch.csv  executed power (+ discharge / - charge) and SOC of the storage unit
  - storage parameters : 03_simulation_runs/Heuristic_simulation/<case>/storage_units.csv
        capacity, efficiencies, SOC limits

Everything uses the executed dispatch of the calendar month (Jan 1-31, Jun 1-30), priced at
the simulated MCP. With dt = 0.25 h and P the executed power (MW) in each block:

  Charged energy      E_ch  = sum(max(-P, 0)) * dt                                     (MWh)
  Discharged energy   E_dis = sum(max(P, 0))  * dt                                     (MWh)
  Gross revenue       R     = sum(E_dis,t * MCP_t)                                     (M NPR)
  Charging cost       C     = sum(E_ch,t  * MCP_t)                                     (M NPR)
  Net revenue         N     = R - C
  Average purchase    C / E_ch                                                         (NPR/MWh)
  Average selling     R / E_dis                                                        (NPR/MWh)
  Equivalent full cycles   EFC = E_dis / ((SOC_max - SOC_min) * capacity)
  SOC at end of month      SOC at the first block after the month (00:00 of Feb 1 / Jul 1)
  Initial-SOC correction   dR = (SOC_end - SOC_start) * capacity * eta_dis * mean(MCP)
                           (value of the energy left in / taken from the store at month end)
  Adjusted net revenue     N + dR

Prices are converted from INR to NPR with 1 INR = 1.6 NPR.

Usage:  python monthly_storage_metrics.py
Output: monthly_storage_metrics.csv (in this folder) and the table printed on screen.
"""

from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "04_simulation_outputs").is_dir())   # project folder
RESULTS = ROOT / "04_simulation_outputs"     # simulation results
CASES_DIR = ROOT / "03_simulation_runs" / "Heuristic_simulation"       # storage_units.csv per case

STUDY_CASE = "iex_dam"
NPR_PER_INR = 1.6
DT = 0.25  # h per block
MONTHS = {"Jan": ("2026-01-01", "2026-02-01"), "Jun": ("2026-06-01", "2026-07-01")}
PLANTS = {"PSH": "psh", "BESS": "bess"}


def monthly_values(month: str, plant: str) -> dict:
    """Unrounded monthly quantities (energy in MWh, money in NPR). Also used by annual_storage_metrics.py."""
    case = f"iex2026_{month.lower()}_{PLANTS[plant]}"
    res = RESULTS / f"{case}_{STUDY_CASE}"
    start, end = (pd.Timestamp(x) for x in MONTHS[month])
    slots = pd.date_range(start, end - pd.Timedelta("15min"), freq="15min")

    # storage parameters
    st = pd.read_csv(CASES_DIR / case / "storage_units.csv").iloc[0]
    name, cap = st["name"], float(st["capacity"])
    eta_d = float(st["efficiency_discharge"])
    usable = (float(st["max_soc"]) - float(st["min_soc"])) * cap

    # simulated MCP per block (INR/MWh)
    meta = pd.read_csv(res / "market_meta.csv", parse_dates=["product_start"])
    price = meta.groupby("product_start")["price"].first().reindex(slots)

    # executed dispatch and SOC of the storage unit
    ud = pd.read_csv(res / "unit_dispatch.csv", parse_dates=["time"])
    ud = ud[ud["unit"] == name].set_index("time").sort_index()
    ud = ud[~ud.index.duplicated(keep="last")]
    power = ud["power"].reindex(slots).fillna(0.0)
    soc = ud["soc"]
    soc_start = float(soc.get(start, np.nan))
    soc_end = float(soc.get(end, soc.loc[:end].iloc[-1]))

    if price.isna().any():
        raise ValueError(f"{case}: {int(price.isna().sum())} blocks without a price")

    e_dis_t = power.clip(lower=0) * DT
    e_ch_t = (-power.clip(upper=0)) * DT
    e_dis, e_ch = e_dis_t.sum(), e_ch_t.sum()
    gross = (e_dis_t * price).sum() * NPR_PER_INR          # NPR
    cost = (e_ch_t * price).sum() * NPR_PER_INR            # NPR
    net = gross - cost
    d_r = (soc_end - soc_start) * cap * eta_d * price.mean() * NPR_PER_INR

    return {
        "e_ch": e_ch, "e_dis": e_dis, "gross": gross, "cost": cost, "net": net,
        "usable": usable, "soc_start": soc_start, "soc_end": soc_end, "d_r": d_r,
    }


def monthly_metrics(month: str, plant: str) -> dict:
    """Monthly table row, rounded as in the paper (money in million NPR)."""
    v, m = monthly_values(month, plant), 1e6
    return {
        "Charged energy (MWh)": round(v["e_ch"], 1),
        "Discharged energy (MWh)": round(v["e_dis"], 1),
        "Gross discharge revenue (M NPR)": round(v["gross"] / m, 2),
        "Charging cost (M NPR)": round(v["cost"] / m, 2),
        "Net revenue (M NPR)": round(v["net"] / m, 2),
        "Average purchase price (NPR/MWh)": round(v["cost"] / v["e_ch"], 1),
        "Average selling price (NPR/MWh)": round(v["gross"] / v["e_dis"], 1),
        "Equivalent full cycles": round(v["e_dis"] / v["usable"], 2),
        "SOC at end of month (%)": round(v["soc_end"] * 100, 1),
        "Initial-SOC correction (M NPR)": round(v["d_r"] / m, 2),
        "Adjusted net revenue (M NPR)": round((v["net"] + v["d_r"]) / m, 2),
    }


def main() -> None:
    table = pd.DataFrame(
        {f"{plant} {month}": monthly_metrics(month, plant) for month in MONTHS for plant in PLANTS}
    )
    table.index.name = "Quantity"
    table.to_csv(HERE / "monthly_storage_metrics.csv")
    with pd.option_context("display.width", 140):
        print(table.to_string())


if __name__ == "__main__":
    main()
