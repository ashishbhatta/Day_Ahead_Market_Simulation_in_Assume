"""Fast replica of one ASSUME storage case (market + SOC-safe storage strategy) for Monte Carlo.

Reproduces, for one calendar month:
  * supply: power plants bid max_power x availability at marginal cost (naive strategy)
  * demand: 10 inflexible blocks at their fixed prices
  * storage: soc_safe_storage.StorageEnergyHeuristicSafeStrategy (same rule, same limits)
  * clearing: ASSUME PayAsClearRole loop, price = highest accepted supply bid
The replica is checked against the ASSUME runs in check_replica.py before it is used.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

DT = 0.25
NPR_PER_INR = 1.6
PRICE_MIN, PRICE_MAX = 1.0, 10_000.0
MIN_BID_MW = 0.1
MONTHS = {"jan": ("2026-01-01", "2026-02-01"), "jun": ("2026-06-01", "2026-07-01")}


@dataclass
class Case:
    name: str
    month: str
    slots: pd.DatetimeIndex
    sup_price: np.ndarray  # (n_plants,)
    sup_vol: np.ndarray  # (n_slots, n_plants)
    dem_price: np.ndarray  # (n_dem,)
    dem_vol: np.ndarray  # (n_slots, n_dem)
    fc_index: pd.DatetimeIndex  # forecast index (padded)
    forecast: np.ndarray  # base forecast on fc_index
    cap: float
    eta_c: float
    eta_d: float
    soc_min: float
    soc_max: float
    soc0: float
    p_max: float


def load_case(case_dir: Path) -> Case:
    month = case_dir.name.split("_")[1]
    start, end = (pd.Timestamp(x) for x in MONTHS[month])
    slots = pd.date_range(start, end - pd.Timedelta("15min"), freq="15min")

    plants = pd.read_csv(case_dir / "powerplant_units.csv")
    fuel = pd.read_csv(case_dir / "fuel_prices_df.csv").iloc[0]
    fuel_price = plants["fuel_type"].map(lambda f: float(fuel[f]) if f in fuel.index else 0.0)
    mc = (plants["additional_cost"] + fuel_price / plants["efficiency"]).values
    avail = pd.read_csv(case_dir / "availability_df.csv", index_col=0, parse_dates=True).reindex(slots)
    a = np.ones((len(slots), len(plants)))
    for j, n in enumerate(plants["name"]):
        if n in avail.columns:
            a[:, j] = avail[n].values
    sup_vol = a * plants["max_power"].values

    du = pd.read_csv(case_dir / "demand_units.csv", encoding="utf-8-sig").set_index("name")
    dem = pd.read_csv(case_dir / "demand_df.csv", index_col=0, parse_dates=True).reindex(slots)
    dem_price = du.loc[dem.columns, "price"].values.astype(float)

    fc = pd.read_csv(case_dir / "forecasts_df.csv", index_col=0, parse_dates=True)["price_EOM"]
    st = pd.read_csv(case_dir / "storage_units.csv").iloc[0]
    return Case(
        name=case_dir.name, month=month, slots=slots,
        sup_price=mc, sup_vol=sup_vol, dem_price=dem_price, dem_vol=dem.values.astype(float),
        fc_index=fc.index, forecast=fc.values.astype(float),
        cap=float(st["capacity"]), eta_c=float(st["efficiency_charge"]), eta_d=float(st["efficiency_discharge"]),
        soc_min=float(st["min_soc"]), soc_max=float(st["max_soc"]), soc0=float(st["initial_soc"]),
        p_max=float(st["max_power_discharge"]),
    )


def clear(supply, demand, rng):
    """ASSUME PayAsClearRole for one product. supply/demand: lists of (price, volume>0, id).
    Returns (price, accepted volume per id)."""
    supply = sorted(supply, key=lambda o: (o[0], rng.random()))
    demand = sorted(demand, key=lambda o: (o[0], rng.random()), reverse=True)
    acc = {}
    accepted_supply = []
    dem_vol = gen_vol = 0.0
    queue = list(supply)
    for dp, dv, did in demand:
        if not queue:
            continue
        dem_vol += dv
        acc[did] = dv
        while queue and gen_vol < dem_vol:
            sp, sv, sid = queue.pop(0)
            if sp <= dp:
                added = sv - acc.get(sid, 0.0)
                if not acc.get(sid):
                    accepted_supply.append((sp, sid))
                acc[sid] = sv
                gen_vol += added
        diff = gen_vol - dem_vol
        if diff < 0:
            acc[did] = dv + diff
        elif diff > 0:
            sp, sid = accepted_supply[-1]
            sv_full = acc[sid]
            acc[sid] = sv_full - diff
            gen_vol -= diff
            queue.insert(0, (sp, sv_full, sid))
    price = max(p for p, _ in accepted_supply) if accepted_supply else 0.0
    return price, acc


def window_means(index: pd.DatetimeIndex, values: np.ndarray, hours: float = 12.0) -> np.ndarray:
    """Mean of values over [t - 12 h, t + 12 h] clipped to the series (as calculate_price_average)."""
    t = index.values
    lo = np.searchsorted(t, t - np.timedelta64(int(hours * 3600), "s"), side="left")
    hi = np.searchsorted(t, t + np.timedelta64(int(hours * 3600), "s"), side="right")
    cs = np.concatenate([[0.0], np.cumsum(values)])
    return (cs[hi] - cs[lo]) / (hi - lo)


def simulate(case: Case, forecast: np.ndarray | None = None, seed: int = 0) -> dict:
    rng = np.random.default_rng(seed)
    fc = case.forecast if forecast is None else forecast
    avg = window_means(case.fc_index, fc)
    pos = case.fc_index.get_indexer(case.slots)
    fc_s, avg_s = fc[pos], avg[pos]

    n = len(case.slots)
    price = np.zeros(n)
    power = np.zeros(n)
    soc = case.soc0
    soc_path = np.zeros(n + 1)
    sup_ids = list(range(len(case.sup_price)))
    dem_ids = [f"d{k}" for k in range(len(case.dem_price))]

    for day0 in range(0, n, 96):
        # --- bids for the day (strategy) ---
        soc_low = soc_high = soc
        bids = {}
        for k in range(day0, day0 + 96):
            p_t, a_t = fc_s[k], avg_s[k]
            if p_t > a_t:
                v = max(0.0, min(case.p_max, (soc_low - case.soc_min) * case.cap * case.eta_d / DT))
                if v < MIN_BID_MW:
                    continue
                soc_low -= v * DT / case.eta_d / case.cap
                bids[k] = (min(PRICE_MAX, a_t / case.eta_d), v)
            elif p_t < a_t:
                v = max(0.0, min(case.p_max, (case.soc_max - soc_high) * case.cap / case.eta_c / DT))
                if v < MIN_BID_MW:
                    continue
                soc_high += v * DT * case.eta_c / case.cap
                bids[k] = (max(PRICE_MIN, a_t * case.eta_c), -v)
        # --- clearing and execution ---
        for k in range(day0, day0 + 96):
            supply = [(case.sup_price[j], case.sup_vol[k, j], j) for j in sup_ids if case.sup_vol[k, j] > 0]
            demand = [(case.dem_price[j], case.dem_vol[k, j], dem_ids[j]) for j in range(len(dem_ids)) if case.dem_vol[k, j] > 0]
            if k in bids:
                bp, bv = bids[k]
                (supply if bv > 0 else demand).append((bp, abs(bv), "S"))
            price[k], acc = clear(supply, demand, rng)
            a = acc.get("S", 0.0)
            p = a if (k in bids and bids[k][1] > 0) else -a
            # execution limits (identical to Storage.execute_current_dispatch)
            if p > 0:
                p = min(p, max(0.0, (soc - case.soc_min) * case.cap * case.eta_d / DT))
                soc -= p * DT / case.eta_d / case.cap
            elif p < 0:
                p = max(p, min(0.0, (soc - case.soc_max) * case.cap / case.eta_c / DT))
                soc -= p * DT * case.eta_c / case.cap
            power[k] = p
            soc_path[k + 1] = soc
    return summarize(case, price, power, soc)


def summarize(case: Case, price, power, soc_end) -> dict:
    dis = np.clip(power, 0, None) * DT
    ch = np.clip(-power, 0, None) * DT
    gross, cost = float((dis * price).sum()), float((ch * price).sum())
    net = gross - cost
    delta_r = (soc_end - case.soc0) * case.cap * case.eta_d * float(price.mean())
    m = 1e6
    return {
        "E_charged_MWh": float(ch.sum()),
        "E_discharged_MWh": float(dis.sum()),
        "gross_M_NPR": gross * NPR_PER_INR / m,
        "cost_M_NPR": cost * NPR_PER_INR / m,
        "net_M_NPR": net * NPR_PER_INR / m,
        "net_adjusted_M_NPR": (net + delta_r) * NPR_PER_INR / m,
        "SOC_end_pct": soc_end * 100,
        "mean_MCP": float(price.mean()),
    }


def perturb(forecast: np.ndarray, rng, pct: float = 0.05) -> np.ndarray:
    """Multiplicative uniform noise U(1-pct, 1+pct) per slot, capped at the price band
    (same perturbation as the original June Monte Carlo forecast file)."""
    return np.clip(forecast * rng.uniform(1 - pct, 1 + pct, size=forecast.shape), PRICE_MIN, PRICE_MAX)
