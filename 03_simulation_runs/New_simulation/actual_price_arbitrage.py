"""Reviewer 3, Comment 1: apply the same storage strategy to the ACTUAL IEX prices.

The plant is a price-taker: it uses the same bidding rule as soc_safe_storage.py, with the actual
IEX MCP as forecast (perfect foresight), and each bid is accepted if the actual price clears it
(sell bid: actual MCP >= bid price; buy bid: actual MCP <= bid price). Accepted energy is settled
at the actual MCP. Results are compared with the simulated-market results (04_simulation_outputs/results_summary.csv).

Usage:  python actual_price_arbitrage.py
Writes: 04_simulation_outputs/actual_price_comparison.csv
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
# project folder = first parent containing 04_simulation_outputs (works wherever the project is placed)
ROOT = next(p for p in HERE.parents if (p / "04_simulation_outputs").is_dir())
OUT = ROOT / "04_simulation_outputs"   # ASSUME results (<case>_iex_dam) and summaries
sys.path.insert(0, str(HERE / "monte_carlo"))
import fast_storage_market as fsm  # noqa: E402

CASES = ["iex2026_jan_psh", "iex2026_jan_bess", "iex2026_jun_psh", "iex2026_jun_bess"]
OPERATING_DAYS, SIMULATED_DAYS = 345, 31 + 30
N_OP = OPERATING_DAYS / SIMULATED_DAYS
ARR = {"psh": 2122.0, "bess": 1915.0}


def price_taker(case: fsm.Case, actual_padded: pd.Series) -> dict:
    """Same rule and SOC limits as the simulation, settled at the actual MCP."""
    fc_index = actual_padded.index
    fc = actual_padded.values.astype(float)
    avg = fsm.window_means(fc_index, fc)
    pos = fc_index.get_indexer(case.slots)
    price, avg_s = fc[pos], avg[pos]
    n = len(case.slots)
    power = np.zeros(n)
    soc = case.soc0
    for day0 in range(0, n, 96):
        soc_low = soc_high = soc
        bids = {}
        for k in range(day0, day0 + 96):
            p_t, a_t = price[k], avg_s[k]
            if p_t > a_t:
                v = max(0.0, min(case.p_max, (soc_low - case.soc_min) * case.cap * case.eta_d / fsm.DT))
                if v < fsm.MIN_BID_MW:
                    continue
                soc_low -= v * fsm.DT / case.eta_d / case.cap
                bids[k] = (min(fsm.PRICE_MAX, a_t / case.eta_d), v)
            elif p_t < a_t:
                v = max(0.0, min(case.p_max, (case.soc_max - soc_high) * case.cap / case.eta_c / fsm.DT))
                if v < fsm.MIN_BID_MW:
                    continue
                soc_high += v * fsm.DT * case.eta_c / case.cap
                bids[k] = (max(fsm.PRICE_MIN, a_t * case.eta_c), -v)
        for k in range(day0, day0 + 96):
            if k not in bids:
                continue
            bp, bv = bids[k]
            p = bv if (bv > 0 and price[k] >= bp) or (bv < 0 and price[k] <= bp) else 0.0
            if p > 0:
                p = min(p, max(0.0, (soc - case.soc_min) * case.cap * case.eta_d / fsm.DT))
                soc -= p * fsm.DT / case.eta_d / case.cap
            elif p < 0:
                p = max(p, min(0.0, (soc - case.soc_max) * case.cap / case.eta_c / fsm.DT))
                soc -= p * fsm.DT * case.eta_c / case.cap
            power[k] = p
    r = fsm.summarize(case, price, power, soc)
    dis, ch = np.clip(power, 0, None) * fsm.DT, np.clip(-power, 0, None) * fsm.DT
    r["avg_sell_NPR_MWh"] = float((dis * price).sum() / dis.sum() * fsm.NPR_PER_INR)
    r["avg_buy_NPR_MWh"] = float((ch * price).sum() / ch.sum() * fsm.NPR_PER_INR)
    r["EFC"] = float(dis.sum() / ((case.soc_max - case.soc_min) * case.cap))
    return r


def daily_spread(s: pd.Series) -> float:
    g = s.groupby(s.index.date)
    return float((g.max() - g.min()).mean())


def main():
    sim = pd.read_csv(OUT / "results_summary.csv", index_col=0)
    rows = []
    for name in CASES:
        c = fsm.load_case(HERE / name)
        actual = pd.read_csv(HERE / name / "forecasts_df_actual_mcp.csv", index_col=0, parse_dates=True)["price_EOM"]
        r = price_taker(c, actual)
        s = sim[name]
        month = name.split("_")[1]
        sim_mcp = (
            pd.read_csv(OUT / f"iex2026_{month}_nostorage_iex_dam" / "market_meta.csv", parse_dates=["product_start"])
            .groupby("product_start")["price"].first().reindex(c.slots)
        )
        act_mcp = actual.reindex(c.slots)
        rows.append({
            "case": name,
            "daily spread simulated (INR/MWh)": round(daily_spread(sim_mcp), 1),
            "daily spread actual (INR/MWh)": round(daily_spread(act_mcp), 1),
            "E_dis simulated (MWh)": float(s["E_discharged_MWh"]),
            "E_dis actual (MWh)": round(r["E_discharged_MWh"], 1),
            "E_ch simulated (MWh)": float(s["E_charged_MWh"]),
            "E_ch actual (MWh)": round(r["E_charged_MWh"], 1),
            "avg buy simulated (NPR/MWh)": float(s["avg_purchase_price_NPR_MWh"]),
            "avg buy actual (NPR/MWh)": round(r["avg_buy_NPR_MWh"], 1),
            "avg sell simulated (NPR/MWh)": float(s["avg_selling_price_NPR_MWh"]),
            "avg sell actual (NPR/MWh)": round(r["avg_sell_NPR_MWh"], 1),
            "EFC simulated": float(s["equivalent_full_cycles"]),
            "EFC actual": round(r["EFC"], 2),
            "gross simulated (M NPR)": float(s["gross_revenue_M_NPR"]),
            "gross actual (M NPR)": round(r["gross_M_NPR"], 2),
            "cost simulated (M NPR)": float(s["charging_cost_M_NPR"]),
            "cost actual (M NPR)": round(r["cost_M_NPR"], 2),
            "net simulated (M NPR)": float(s["net_revenue_M_NPR"]),
            "net actual (M NPR)": round(r["net_M_NPR"], 2),
            "adjusted net simulated (M NPR)": float(s["net_revenue_adjusted_M_NPR"]),
            "adjusted net actual (M NPR)": round(r["net_adjusted_M_NPR"], 2),
            "SOC end actual (%)": round(r["SOC_end_pct"], 1),
        })
    df = pd.DataFrame(rows).set_index("case")
    df["adjusted net change (%)"] = ((df["adjusted net actual (M NPR)"] / df["adjusted net simulated (M NPR)"] - 1) * 100).round(1)
    out = df.T
    for plant in ("psh", "bess"):
        j, u = f"iex2026_jan_{plant}", f"iex2026_jun_{plant}"
        a_sim = N_OP * (df.loc[j, "adjusted net simulated (M NPR)"] + df.loc[u, "adjusted net simulated (M NPR)"])
        a_act = N_OP * (df.loc[j, "adjusted net actual (M NPR)"] + df.loc[u, "adjusted net actual (M NPR)"])
        print(f"{plant.upper()} annual (345 d): simulated {a_sim:.1f}, actual prices {a_act:.1f} M NPR "
              f"({(a_act / a_sim - 1) * 100:+.1f}%), gap {ARR[plant] - a_sim:.1f} -> {ARR[plant] - a_act:.1f}")
    out.to_csv(OUT / "actual_price_comparison.csv")
    print(out.to_string())


if __name__ == "__main__":
    main()
