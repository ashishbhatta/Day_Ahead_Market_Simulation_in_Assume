"""Fast replica of the ASSUME no-storage market (naive bids + pay_as_clear) for capacity calibration.

Supply: each plant bids max_power x availability at marginal cost
        (additional_cost + fuel_price / efficiency); availability is matched by unit name, as in
        ASSUME (units without an availability column are fully available).
Demand: each demand block bids its volume at its fixed price.
Clearing: same loop as assume/markets/clearing_algorithms/simple.py (PayAsClearRole); the price is
          the highest accepted supply bid.
"""

from pathlib import Path

import numpy as np
import pandas as pd

MONTH = ("2026-01-01", "2026-01-31 23:45")


def load(folder: Path):
    plants = pd.read_csv(folder / "powerplant_units.csv")
    fuel = pd.read_csv(folder / "fuel_prices_df.csv").iloc[0]
    fuel_price = plants["fuel_type"].map(lambda f: float(fuel[f]) if f in fuel.index else 0.0)
    plants["mc"] = plants["additional_cost"] + fuel_price / plants["efficiency"]
    avail = pd.read_csv(folder / "availability_df.csv", index_col=0, parse_dates=True).loc[MONTH[0] : MONTH[1]]
    dem_units = pd.read_csv(folder / "demand_units.csv", encoding="utf-8-sig")
    dem = pd.read_csv(folder / "demand_df.csv", index_col=0, parse_dates=True).loc[MONTH[0] : MONTH[1]]
    return plants, avail, dem_units, dem


def clear_slot(sup_p, sup_v, dem_p, dem_v):
    s = sorted(zip(sup_p, sup_v))
    d = sorted(zip(dem_p, dem_v), reverse=True)
    dem_vol = gen_vol = 0.0
    accepted_prices = []
    i = 0
    partial_left = None  # (price, volume) of a partly accepted supply bid put back at the front
    for dp, dv in d:
        if i >= len(s) and partial_left is None:
            continue
        dem_vol += dv
        while gen_vol < dem_vol and (partial_left is not None or i < len(s)):
            if partial_left is not None:
                sp, sv = partial_left
                partial_left = None
                if sp <= dp:  # otherwise ASSUME drops the remainder
                    gen_vol += sv
                continue
            sp, sv = s[i]
            i += 1
            if sp <= dp:
                accepted_prices.append(sp)
                gen_vol += sv
        diff = gen_vol - dem_vol
        if diff > 0:
            partial_left = (accepted_prices[-1], diff)
            gen_vol -= diff
    return max(accepted_prices) if accepted_prices else 0.0


def simulate(plants, avail, dem_units, dem, scale=None):
    """scale: dict technology -> capacity factor (default 1)."""
    scale = scale or {}
    cap = plants["max_power"] * plants["technology"].map(lambda t: scale.get(t, 1.0))
    names = plants["name"].tolist()
    a = np.ones((len(avail), len(names)))
    for j, n in enumerate(names):
        if n in avail.columns:
            a[:, j] = avail[n].values
    vol = a * cap.values
    mc = plants["mc"].values
    dp = dem_units.set_index("name").loc[dem.columns, "price"].values
    prices = [clear_slot(mc, vol[k], dp, dem.values[k]) for k in range(len(dem))]
    return pd.Series(prices, index=dem.index)


def score(sim, actual):
    return {
        "mean": round(sim.mean(), 1),
        "MAE": round((sim - actual).abs().mean(), 1),
        "r": round(sim.corr(actual), 3),
    }
