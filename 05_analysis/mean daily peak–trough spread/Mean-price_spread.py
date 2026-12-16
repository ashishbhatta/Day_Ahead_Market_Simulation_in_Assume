#!/usr/bin/env python3
"""Mean daily peak-trough spread of MCP: actual (snapshot) vs simulated (market orders).

Daily peak-trough spread = (highest price of the day) - (lowest price of the day).
The mean is taken over all days in the period.

Place this file anywhere inside ...\\market anlaysis (e.g.
05_analysis\\mean daily peak-trough spread) and run:

    python mean_daily_spread.py

What it does
------------
1. Reads every snapshot in  01_raw_data\\IEX_market_snapshot  and reports its
   mean daily peak-trough spread (actual prices).
2. Finds every 'market_orders.csv' under  04_simulation_outputs, detects the
   month from the run's folder name, matches it to the snapshot of that month
   and reports the simulated mean daily spread next to the actual one.
   (Both are computed on the same timestamps so the comparison is fair.)
3. Saves the tables to CSV files next to the script.

Optional overrides:
    python mean_daily_spread.py --raw "<snapshot folder>" --sim "<simulation folder>"
"""
import argparse
import re
from pathlib import Path

import pandas as pd

MONTHS = ["january", "february", "march", "april", "may", "june", "july",
          "august", "september", "october", "november", "december"]
MONTH_LOOKUP = {m[:3]: m for m in MONTHS} | {m: m for m in MONTHS} | {"sept": "september"}

SCRIPT_DIR = Path(__file__).resolve().parent


def find_base() -> Path:
    """Walk up from this script until the folder holding 01_raw_data is found."""
    for folder in [SCRIPT_DIR, *SCRIPT_DIR.parents]:
        if (folder / "01_raw_data").exists():
            return folder
    return SCRIPT_DIR.parent


BASE = find_base()


def month_from_path(csv_path: Path, stop_at: Path):
    for folder in [csv_path.parent, *csv_path.parent.parents]:
        if folder == stop_at.parent:
            break
        for token in re.split(r"[^a-z]+", folder.name.lower()):
            if token in MONTH_LOOKUP:
                return MONTH_LOOKUP[token]
    return None


def snapshot_files(raw_dir: Path):
    return [f for f in sorted(raw_dir.rglob("*.xls*")) if not f.name.startswith("~$")]


def snapshot_month(f: Path):
    name = f.name.lower()
    return next((m for m in MONTHS if m in name), None)


def load_actual(path):
    raw = pd.read_excel(path, skiprows=4)
    raw["Hour_num"] = pd.to_numeric(raw["Hour"], errors="coerce")
    df = raw.dropna(subset=["Hour_num"]).copy()  # drop Total/Max/Min/Avg rows
    df["datetime"] = df.apply(
        lambda r: pd.to_datetime(
            f"{str(r['Date']).strip()} {str(r['Time Block']).split(' - ')[0].strip()}",
            format="%d-%m-%Y %H:%M",
        ),
        axis=1,
    )
    df["actual_mcp"] = pd.to_numeric(df["MCP (Rs/MWh) *"], errors="coerce")
    return df[["datetime", "actual_mcp"]].dropna()


def load_simulated(path):
    df = pd.read_csv(path)
    df["datetime"] = pd.to_datetime(df["start_time"])
    df = df.groupby("datetime")["accepted_price"].first().reset_index()
    return df.rename(columns={"accepted_price": "simulated_mcp"})


def mean_daily_spread(df: pd.DataFrame, col: str):
    """Return (mean daily peak-trough spread, number of days)."""
    daily = df.groupby(df["datetime"].dt.date)[col].agg(lambda x: x.max() - x.min())
    return daily.mean(), len(daily)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, default=BASE / "01_raw_data" / "IEX_market_snapshot")
    ap.add_argument("--sim", type=Path, default=BASE / "04_simulation_outputs")
    args = ap.parse_args()

    pd.set_option("display.width", 220, "display.max_columns", None,
                  "display.float_format", "{:.2f}".format)

    # ---- 1. Snapshots (actual prices) ----
    cache, snap_rows = {}, []
    for f in snapshot_files(args.raw):
        try:
            a = load_actual(f)
        except Exception as e:
            print(f"[warn] could not read snapshot {f.name}: {e}")
            continue
        cache[f] = a
        spread, n_days = mean_daily_spread(a, "actual_mcp")
        snap_rows.append({
            "snapshot": f.name,
            "period": f"{a['datetime'].min().date()} to {a['datetime'].max().date()}",
            "days": n_days,
            "mean_daily_spread_Rs_per_MWh": spread,
        })

    if snap_rows:
        snap_df = pd.DataFrame(snap_rows)
        print("--- Mean daily peak-trough spread: ACTUAL (snapshots) ---")
        print(snap_df.to_string(index=False))
        snap_df.round(2).to_csv(SCRIPT_DIR / "snapshot_daily_spread.csv", index=False)
    else:
        print(f"[warn] no snapshot files found in {args.raw}")

    # ---- 2. Market orders (simulated) vs actual ----
    # runs directly in the folder = the paper's runs; subfolders (dmas, ...) hold other bidding agents
    order_files = sorted(args.sim.glob("*/market_orders.csv")) or sorted(args.sim.rglob("market_orders.csv"))
    print(f"\nFound {len(order_files)} market_orders.csv file(s)")

    rows = []
    for csv_path in order_files:
        run = csv_path.parent.relative_to(args.sim).as_posix()
        month = month_from_path(csv_path, args.sim)
        if month is None:
            print(f"[skip] {run}: could not detect month from folder name")
            continue
        snap = next((f for f in cache if snapshot_month(f) == month), None)
        if snap is None:
            print(f"[skip] {run}: no snapshot for '{month}' in {args.raw}")
            continue

        df = pd.merge(cache[snap], load_simulated(csv_path), on="datetime", how="inner").dropna()
        if df.empty:
            print(f"[skip] {run}: no overlapping timestamps with {snap.name}")
            continue

        act, n_days = mean_daily_spread(df, "actual_mcp")
        sim, _ = mean_daily_spread(df, "simulated_mcp")
        rows.append({
            "run": run,
            "month": month.capitalize(),
            "days": n_days,
            "actual_spread": act,
            "simulated_spread": sim,
            "difference": sim - act,
            "difference_%": (sim - act) / act * 100,
        })

    if not rows:
        raise SystemExit("No runs could be evaluated.")

    summary = pd.DataFrame(rows)
    print("\n--- Mean daily peak-trough spread: SIMULATED vs ACTUAL (Rs/MWh) ---")
    print(summary.to_string(index=False))
    out = SCRIPT_DIR / "mean_daily_spread_summary.csv"
    summary.round(2).to_csv(out, index=False)
    print(f"\nSaved: {out}")


if __name__ == "__main__":
    main()