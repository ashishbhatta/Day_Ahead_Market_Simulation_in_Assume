"""Summarise the Monte Carlo results against the base (perfect-forecast) runs.

Writes results/mc_summary.csv and results/mc_annual.csv and prints both.
"""

from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
OUT = next(p for p in HERE.parents if (p / "04_simulation_outputs").is_dir()) / "04_simulation_outputs"
RES = HERE / "results"
OPERATING_DAYS = 345  # 365 days less 20 days of outage (same as the LCOS / ARR assessment)
SIMULATED_DAYS = 31 + 30  # January + June
N_OP = OPERATING_DAYS / SIMULATED_DAYS  # annual = 345/61 x (Jan + Jun), approx. 5.656
ARR = {"psh": 2122.0, "bess": 1915.0}
CASES = ["iex2026_jan_psh", "iex2026_jan_bess", "iex2026_jun_psh", "iex2026_jun_bess"]


def stats(x: pd.Series, base: float) -> dict:
    return {
        "n": len(x),
        "base": round(base, 2),
        "mean": round(x.mean(), 2),
        "std": round(x.std(), 2),
        "std_error_of_mean": round(x.std() / np.sqrt(len(x)), 3),
        "p5": round(x.quantile(0.05), 2),
        "p95": round(x.quantile(0.95), 2),
        "change_of_mean_vs_base_pct": round((x.mean() / base - 1) * 100, 2),
    }


def main():
    base = pd.read_csv(OUT / "results_summary.csv", index_col=0)
    rows, data = [], {}
    for case in CASES:
        f = RES / f"{case}.csv"
        if not f.exists():
            continue
        df = pd.read_csv(f)
        data[case] = df.set_index("run")
        rows.append({"case": case, **stats(df["net_adjusted_M_NPR"], float(base.loc["net_revenue_adjusted_M_NPR", case]))})
    s = pd.DataFrame(rows).set_index("case")
    s.to_csv(RES / "mc_summary.csv")
    print("Monthly adjusted net revenue (M NPR)\n", s.T.to_string(), "\n")

    ann = []
    for plant in ("psh", "bess"):
        j, u = f"iex2026_jan_{plant}", f"iex2026_jun_{plant}"
        if j in data and u in data:
            idx = data[j].index.intersection(data[u].index)
            x = N_OP * (data[j].loc[idx, "net_adjusted_M_NPR"] + data[u].loc[idx, "net_adjusted_M_NPR"])
            b = N_OP * (float(base.loc["net_revenue_adjusted_M_NPR", j]) + float(base.loc["net_revenue_adjusted_M_NPR", u]))
            ann.append({"plant": plant.upper(), **stats(x, b), "ARR": ARR[plant],
                        "gap_at_mean": round(ARR[plant] - x.mean(), 1)})
    if ann:
        a = pd.DataFrame(ann).set_index("plant")
        a.to_csv(RES / "mc_annual.csv")
        print("Annual earning (M NPR), 345/61 x (Jan + Jun) = 345 operating days, runs paired by index\n", a.T.to_string())


if __name__ == "__main__":
    main()
