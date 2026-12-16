"""Arbitrage revenue in the simulated market and with actual IEX prices (paper Section 4.1, Table 11).

The simulated daily price spreads are narrower than the observed ones. To assess the impact, the
same heuristic storage strategy is applied to the ACTUAL IEX market clearing prices (MCP) of
January and June 2026. The plant is a price-taker: same bidding rule, bid prices and SOC limits,
with the actual IEX MCP as its price forecast.

Inputs (read in place, nothing is copied into this folder), inside the project folder:
  03_simulation_runs/Heuristic_simulation/<case>/forecasts_df_actual_mcp.csv   actual IEX MCP (INR/MWh)
  03_simulation_runs/Heuristic_simulation/<case>/storage_units.csv             storage parameters
  04_simulation_outputs/<case>_iex_dam/                  simulated-market run
        market_meta.csv (MCP), unit_dispatch.csv (executed power, SOC)
  04_simulation_outputs/iex2026_<month>_nostorage_iex_dam/market_meta.csv
        simulated MCP without storage (for the simulated daily spread)

1. Heuristic strategy (same as soc_safe_storage.py, used in the simulation)
   For each day, before delivery, the plant bids for all 96 blocks of the next day.
   For each block t: mean_t = mean forecast price over [t - 12 h, t + 12 h]
       forecast p_t > mean_t -> sell bid at price mean_t / eta_dis, volume limited so that the
                                SOC planned for the day never falls below SOC_min
       forecast p_t < mean_t -> buy bid  at price mean_t * eta_ch,  volume limited so that the
                                SOC planned for the day never rises above SOC_max
   Volume = min(rated power, energy limit); bids below 0.1 MW are not placed (IEX minimum);
   bid prices are kept inside the IEX price band [1, 10,000] INR/MWh.

2. Price-taker with actual prices
   forecast = actual IEX MCP (perfect foresight). A sell bid is accepted if actual MCP >= bid
   price, a buy bid if actual MCP <= bid price. Accepted power is executed within the actual SOC
   limits and settled at the actual MCP. SOC starts at 50 % on the 1st of the month.

3. Quantities (dt = 0.25 h, 1 INR = 1.6 NPR) - same formulas for both markets
   Mean daily spread  = mean over days of (max MCP - min MCP of the day)              (INR/MWh)
                        simulated: no-storage simulated MCP; actual: actual IEX MCP
   Charged / discharged energy = sum of max(-P,0) dt / max(P,0) dt                    (MWh)
   Gross revenue / charging cost = sum of E_dis x MCP x 1.6 / E_ch x MCP x 1.6        (M NPR)
   Avg. buy price = charging cost / E_ch;  avg. sell price = gross revenue / E_dis     (NPR/MWh)
   Equivalent full cycles = E_dis / ((SOC_max - SOC_min) x capacity)
   Initial-SOC correction = (SOC_end - SOC_start) x capacity x eta_dis x mean MCP x 1.6
   Adjusted net revenue   = gross revenue - charging cost + initial-SOC correction
   Annual net revenue     = 345/61 x (adjusted net revenue Jan + Jun)                 (M NPR/yr)
   Change vs simulated    = annual actual / annual simulated - 1
   ARR recovered          = annual net revenue / ARR;  revenue gap = ARR - annual net revenue

Usage:  python actual_vs_simulated_revenue.py
Output (this folder): table11_actual_vs_simulated.csv, annual_actual_vs_simulated.csv
"""

from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "04_simulation_outputs").is_dir())   # project folder
CASES_DIR = ROOT / "03_simulation_runs" / "Heuristic_simulation"
RESULTS = ROOT / "04_simulation_outputs"

DT = 0.25
NPR_PER_INR = 1.6
PRICE_MIN, PRICE_MAX = 1.0, 10_000.0
MIN_BID_MW = 0.1
WINDOW_H = 12
MONTHS = {"Jan": ("2026-01-01", "2026-02-01"), "Jun": ("2026-06-01", "2026-07-01")}
PLANTS = {"PSH": "psh", "BESS": "bess"}
N_OP = 345 / (31 + 30)
ARR_M_NPR = {"PSH": 2122.0, "BESS": 1915.0}   # 345 d x H x 100 MW x LCOS (H = 6 h PSH, 4 h BESS)


# --------------------------------------------------------------------------- helpers
def month_slots(month: str) -> pd.DatetimeIndex:
    start, end = (pd.Timestamp(x) for x in MONTHS[month])
    return pd.date_range(start, end - pd.Timedelta("15min"), freq="15min")


def window_means(prices: pd.Series) -> pd.Series:
    """Mean price over [t - 12 h, t + 12 h], clipped to the available series."""
    t = prices.index.values
    w = np.timedelta64(WINDOW_H * 3600, "s")
    lo = np.searchsorted(t, t - w, side="left")
    hi = np.searchsorted(t, t + w, side="right")
    cs = np.concatenate([[0.0], np.cumsum(prices.values)])
    return pd.Series((cs[hi] - cs[lo]) / (hi - lo), index=prices.index)


def daily_spread(mcp: pd.Series) -> float:
    g = mcp.groupby(mcp.index.date)
    return float((g.max() - g.min()).mean())


def metrics(price: pd.Series, power: pd.Series, soc_start: float, soc_end: float, st: pd.Series) -> dict:
    """Monthly quantities (unrounded); money in NPR."""
    cap, eta_d = float(st["capacity"]), float(st["efficiency_discharge"])
    dis = power.clip(lower=0) * DT
    ch = (-power.clip(upper=0)) * DT
    gross = float((dis * price).sum()) * NPR_PER_INR
    cost = float((ch * price).sum()) * NPR_PER_INR
    d_r = (soc_end - soc_start) * cap * eta_d * float(price.mean()) * NPR_PER_INR
    return {
        "e_ch": float(ch.sum()), "e_dis": float(dis.sum()), "gross": gross, "cost": cost,
        "buy": cost / ch.sum(), "sell": gross / dis.sum(),
        "efc": dis.sum() / ((float(st["max_soc"]) - float(st["min_soc"])) * cap),
        "adj": gross - cost + d_r, "soc_end": soc_end,
    }


# --------------------------------------------------------------------------- simulated market
def simulated(month: str, plant: str, st: pd.Series) -> dict:
    case = f"iex2026_{month.lower()}_{PLANTS[plant]}"
    res = RESULTS / f"{case}_iex_dam"
    slots = month_slots(month)
    end = slots[-1] + pd.Timedelta("15min")
    meta = pd.read_csv(res / "market_meta.csv", parse_dates=["product_start"])
    price = meta.groupby("product_start")["price"].first().reindex(slots)
    ud = pd.read_csv(res / "unit_dispatch.csv", parse_dates=["time"])
    ud = ud[ud["unit"] == st["name"]].set_index("time").sort_index()
    ud = ud[~ud.index.duplicated(keep="last")]
    power = ud["power"].reindex(slots).fillna(0.0)
    soc_end = float(ud["soc"].get(end, ud["soc"].loc[:end].iloc[-1]))
    return metrics(price, power, float(ud["soc"][slots[0]]), soc_end, st)


# --------------------------------------------------------------------------- price-taker, actual prices
def price_taker(month: str, actual: pd.Series, st: pd.Series) -> dict:
    """Same bidding rule as the simulation; forecast and settlement = actual IEX MCP."""
    cap = float(st["capacity"])
    eta_c, eta_d = float(st["efficiency_charge"]), float(st["efficiency_discharge"])
    soc_min, soc_max, p_max = float(st["min_soc"]), float(st["max_soc"]), float(st["max_power_discharge"])

    slots = month_slots(month)
    mean = window_means(actual).reindex(slots).values    # window uses the padded series
    price = actual.reindex(slots).values
    n = len(slots)
    power = np.zeros(n)
    soc = soc_start = float(st["initial_soc"])

    for day0 in range(0, n, 96):
        # bids for the next day, planned from the SOC at the start of the day
        soc_low = soc_high = soc
        bids = {}
        for k in range(day0, day0 + 96):
            if price[k] > mean[k]:                                           # sell
                v = max(0.0, min(p_max, (soc_low - soc_min) * cap * eta_d / DT))
                if v < MIN_BID_MW:
                    continue
                soc_low -= v * DT / eta_d / cap
                bids[k] = (min(PRICE_MAX, mean[k] / eta_d), v)
            elif price[k] < mean[k]:                                         # buy
                v = max(0.0, min(p_max, (soc_max - soc_high) * cap / eta_c / DT))
                if v < MIN_BID_MW:
                    continue
                soc_high += v * DT * eta_c / cap
                bids[k] = (max(PRICE_MIN, mean[k] * eta_c), -v)
        # acceptance at the actual MCP and execution within the SOC limits
        for k, (bid_price, vol) in bids.items():
            accepted = (vol > 0 and price[k] >= bid_price) or (vol < 0 and price[k] <= bid_price)
            if not accepted:
                continue
            if vol > 0:
                p = min(vol, max(0.0, (soc - soc_min) * cap * eta_d / DT))
                soc -= p * DT / eta_d / cap
            else:
                p = max(vol, min(0.0, (soc - soc_max) * cap / eta_c / DT))
                soc -= p * DT * eta_c / cap
            power[k] = p

    return metrics(pd.Series(price, index=slots), pd.Series(power, index=slots), soc_start, soc, st)


# --------------------------------------------------------------------------- tables
ROWS = [  # (label, key, scale, decimals)
    ("Mean daily spread (INR/MWh)", "spread", 1, 1),
    ("Charged energy (MWh)", "e_ch", 1, 1),
    ("Discharged energy (MWh)", "e_dis", 1, 1),
    ("Avg. buy price (NPR/MWh)", "buy", 1, 1),
    ("Avg. sell price (NPR/MWh)", "sell", 1, 1),
    ("Equivalent full cycles", "efc", 1, 2),
    ("Gross revenue (M NPR)", "gross", 1e-6, 2),
    ("Charging cost (M NPR)", "cost", 1e-6, 2),
    ("Adjusted net revenue (M NPR)", "adj", 1e-6, 2),
    ("SOC at end of month (%)", "soc_end", 100, 1),
]


def main() -> None:
    results = {}
    for month in MONTHS:
        slots = month_slots(month)
        nostor = pd.read_csv(RESULTS / f"iex2026_{month.lower()}_nostorage_iex_dam" / "market_meta.csv",
                             parse_dates=["product_start"])
        spread_sim = daily_spread(nostor.groupby("product_start")["price"].first().reindex(slots))
        for plant in PLANTS:
            case_dir = CASES_DIR / f"iex2026_{month.lower()}_{PLANTS[plant]}"
            st = pd.read_csv(case_dir / "storage_units.csv").iloc[0]
            actual = pd.read_csv(case_dir / "forecasts_df_actual_mcp.csv", index_col=0, parse_dates=True)["price_EOM"]
            sim, act = simulated(month, plant, st), price_taker(month, actual, st)
            sim["spread"], act["spread"] = spread_sim, daily_spread(actual.reindex(slots))
            results[(plant, month, "Sim.")] = sim
            results[(plant, month, "Actual")] = act

    # Table 11
    cols = [(p, m, s) for m in MONTHS for p in PLANTS for s in ("Sim.", "Actual")]
    t11 = pd.DataFrame(
        {f"{p} {m} {s}": [round(results[(p, m, s)][k] * f, d) for _, k, f, d in ROWS] for p, m, s in cols},
        index=[r[0] for r in ROWS],
    )
    t11.index.name = "Quantity"
    t11.to_csv(HERE / "table11_actual_vs_simulated.csv")

    # annual comparison
    annual = {}
    for plant in PLANTS:
        a = {s: N_OP * (results[(plant, "Jan", s)]["adj"] + results[(plant, "Jun", s)]["adj"]) / 1e6
             for s in ("Sim.", "Actual")}
        arr = ARR_M_NPR[plant]
        annual[plant] = {
            "Annual net revenue, simulated market (M NPR/yr)": round(a["Sim."], 1),
            "Annual net revenue, actual prices (M NPR/yr)": round(a["Actual"], 1),
            "Change with actual prices (%)": round((a["Actual"] / a["Sim."] - 1) * 100, 1),
            "ARR (M NPR/yr)": arr,
            "ARR recovered, simulated (%)": round(a["Sim."] / arr * 100, 1),
            "ARR recovered, actual prices (%)": round(a["Actual"] / arr * 100, 1),
            "Revenue gap, simulated (M NPR/yr)": round(arr - a["Sim."], 1),
            "Revenue gap, actual prices (M NPR/yr)": round(arr - a["Actual"], 1),
        }
    ann = pd.DataFrame(annual)
    ann.index.name = "Quantity"
    ann.to_csv(HERE / "annual_actual_vs_simulated.csv")

    with pd.option_context("display.width", 200, "display.max_columns", 20):
        print("Table 11 - simulated market vs actual IEX prices (price-taker)\n")
        print(t11.to_string())
        print("\nAnnual (345 operating days)\n")
        print(ann.to_string())


if __name__ == "__main__":
    main()
