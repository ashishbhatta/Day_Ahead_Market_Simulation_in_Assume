"""Validate the four runs and compute the results the reviewers asked for.

Usage (after run_simulations.py):
    python validate_results.py

Writes  04_simulation_outputs/results_summary.csv  and  results_summary.md
Everything is computed from the EXECUTED dispatch (unit_dispatch.csv), restricted to the
calendar month, priced at the simulated MCP (market_meta.csv).

Checks per run (all must pass):
  1. every 15-min slot of the month has a price and a dispatch value (no missing slots)
  2. SOC stays within [min_soc, max_soc]
  3. energy balance closes:  E_ch*eta_c - E_dis/eta_d = (SOC_end - SOC_start)*capacity
  4. accepted market volume = executed dispatch in every slot
  5. net revenue <= E_dis * price cap
"""

from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
# project folder = first parent containing 04_simulation_outputs (works wherever the project is placed)
ROOT = next(p for p in HERE.parents if (p / "04_simulation_outputs").is_dir())
OUT = ROOT / "04_simulation_outputs"   # ASSUME results (<case>_iex_dam) and summaries
STUDY_CASE = "iex_dam"
NPR_PER_INR = 1.6
PRICE_CAP_INR = 10_000
OPERATING_DAYS = 345  # 365 days less 20 days of outage (same as the LCOS / ARR assessment)
SIMULATED_DAYS = 31 + 30  # January + June
N_OP = OPERATING_DAYS / SIMULATED_DAYS  # annual = 345/61 x (Jan + Jun), approx. 5.656
ARR_M_NPR = {"psh": 2122.0, "bess": 1915.0}
MONTHS = {"jan": ("2026-01-01", "2026-02-01"), "jun": ("2026-06-01", "2026-07-01")}
TOL_MWH = 0.5  # tolerance for balance / accepted-vs-executed checks


def analyse(month: str, plant: str) -> dict:
    case = f"iex2026_{month}_{plant}"
    res_dir = OUT / f"{case}_{STUDY_CASE}"
    start, end = (pd.Timestamp(x) for x in MONTHS[month])
    slots = pd.date_range(start, end - pd.Timedelta("15min"), freq="15min")
    dt = 0.25

    st = pd.read_csv(HERE / case / "storage_units.csv").iloc[0]
    name, cap = st["name"], float(st["capacity"])
    eta_c, eta_d = float(st["efficiency_charge"]), float(st["efficiency_discharge"])
    soc_min, soc_max = float(st["min_soc"]), float(st["max_soc"])

    # --- prices ---
    meta = pd.read_csv(res_dir / "market_meta.csv", parse_dates=["product_start"])
    price = meta.groupby("product_start")["price"].first().reindex(slots)

    # --- executed dispatch ---
    ud = pd.read_csv(res_dir / "unit_dispatch.csv", parse_dates=["time"])
    ud = ud[ud["unit"] == name].set_index("time").sort_index()
    ud = ud[~ud.index.duplicated(keep="last")]
    power = ud["power"].reindex(slots)
    soc_series = ud["soc"]
    soc_start = float(soc_series.get(start, np.nan))
    soc_end = float(soc_series.get(end, soc_series.loc[:end].iloc[-1]))
    soc_month = soc_series.loc[start:end]

    # --- accepted market volume ---
    mo = pd.read_csv(res_dir / "market_orders.csv", parse_dates=["start_time"])
    mo = mo[mo["unit_id"] == name].groupby("start_time")["accepted_volume"].sum()
    accepted = mo.reindex(slots).fillna(0.0)

    missing_price = int(price.isna().sum())
    missing_power = int(power.isna().sum())
    power = power.fillna(0.0)

    dis = power.clip(lower=0) * dt
    ch = (-power.clip(upper=0)) * dt
    e_dis, e_ch = float(dis.sum()), float(ch.sum())
    gross = float((dis * price).sum())
    cost = float((ch * price).sum())
    net = gross - cost

    balance_resid = e_ch * eta_c - e_dis / eta_d - (soc_end - soc_start) * cap
    soc_viol = int(((soc_month < soc_min - 1e-6) | (soc_month > soc_max + 1e-6)).sum())
    mismatch = (accepted - power).abs() * dt
    mean_mcp = float(price.mean())
    delta_r = (soc_end - soc_start) * cap * eta_d * mean_mcp  # Eq. initial_soc_correction
    usable = (soc_max - soc_min) * cap

    checks = {
        "no_missing_slots": missing_price == 0 and missing_power == 0,
        "soc_within_limits": soc_viol == 0,
        "energy_balance_closes": abs(balance_resid) <= TOL_MWH,
        "accepted_equals_executed": float(mismatch.sum()) <= TOL_MWH,
        "below_price_cap_bound": net <= e_dis * PRICE_CAP_INR,
    }
    m = 1e6
    return {
        "case": case,
        "month": month,
        "plant": plant,
        "slots_expected": len(slots),
        "missing_price_slots": missing_price,
        "missing_dispatch_slots": missing_power,
        "charging_slots": int((power < 0).sum()),
        "discharging_slots": int((power > 0).sum()),
        "idle_slots": int((power == 0).sum()),
        "E_charged_MWh": round(e_ch, 2),
        "E_discharged_MWh": round(e_dis, 2),
        "E_ch_per_E_dis": round(e_ch / e_dis, 3) if e_dis else np.nan,
        "gross_revenue_M_NPR": round(gross * NPR_PER_INR / m, 2),
        "charging_cost_M_NPR": round(cost * NPR_PER_INR / m, 2),
        "net_revenue_M_NPR": round(net * NPR_PER_INR / m, 2),
        "avg_purchase_price_NPR_MWh": round(cost / e_ch * NPR_PER_INR, 1) if e_ch else np.nan,
        "avg_selling_price_NPR_MWh": round(gross / e_dis * NPR_PER_INR, 1) if e_dis else np.nan,
        "equivalent_full_cycles": round(e_dis / usable, 2),
        "mean_MCP_INR_MWh": round(mean_mcp, 2),
        "SOC_start_pct": round(soc_start * 100, 2),
        "SOC_end_pct": round(soc_end * 100, 2),
        "initial_SOC_correction_M_NPR": round(delta_r * NPR_PER_INR / m, 2),
        "net_revenue_adjusted_M_NPR": round((net + delta_r) * NPR_PER_INR / m, 2),
        "SOC_violation_slots": soc_viol,
        "energy_balance_residual_MWh": round(balance_resid, 3),
        "accepted_vs_executed_MWh": round(float(mismatch.sum()), 3),
        **{f"check_{k}": v for k, v in checks.items()},
        "ALL_CHECKS_PASS": all(checks.values()),
    }


def main():
    rows = []
    for month in MONTHS:
        for plant in ("psh", "bess"):
            try:
                rows.append(analyse(month, plant))
            except FileNotFoundError as e:
                print(f"skipping iex2026_{month}_{plant}: {e}")
    if not rows:
        return
    df = pd.DataFrame(rows).set_index("case")
    df.T.to_csv(OUT / "results_summary.csv")

    lines = ["# Results summary (executed dispatch, calendar month)", "", df.T.to_string(), ""]
    annual = []
    for plant in ("psh", "bess"):
        sub = df[df.plant == plant].set_index("month")
        if {"jan", "jun"} <= set(sub.index):
            r = N_OP * (sub.loc["jan", "net_revenue_adjusted_M_NPR"] + sub.loc["jun", "net_revenue_adjusted_M_NPR"])
            annual.append(
                {
                    "plant": plant.upper(),
                    "annual_earning_M_NPR": round(r, 1),
                    "ARR_M_NPR": ARR_M_NPR[plant],
                    "revenue_gap_M_NPR": round(ARR_M_NPR[plant] - r, 1),
                    "optimal_bound_M_NPR (/0.85)": round(r / 0.85, 1),
                    "remaining_gap_M_NPR": round(ARR_M_NPR[plant] - r / 0.85, 1),
                }
            )
    if annual:
        a = pd.DataFrame(annual).set_index("plant")
        a.to_csv(OUT / "annual_summary.csv")
        lines += ["# Annual (345/61 x (Jan + Jun) = 345 operating days, adjusted net revenue)", "", a.T.to_string(), ""]
    (OUT / "results_summary.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
