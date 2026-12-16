#!/usr/bin/env python3
"""MAE / RMSE / Pearson of simulated vs actual MCV (Market Clearing Volume) for ALL runs.

Place this file anywhere inside ...\\market anlaysis (e.g. 05_analysis\\mcv_error_metrics) and run:

    python mcv_error_metrics.py

What it does
------------
1. Finds every 'market_orders.csv' under  ..\\04_simulation_outputs  (recursive).
2. Reads the month from the run's folder name (e.g. 'iex2026_jan_nostorage_iex_dam' -> January).
3. Finds the matching snapshot in  ..\\01_raw_data\\IEX_market_snapshot
   (file name containing the month, e.g. 'DAM_Market Snapshot January.xlsx').
4. Actual MCV    = 'MCV (MW)' column of the snapshot.
   Simulated MCV = total accepted SUPPLY volume (sum of positive accepted_volume)
                   per time block in market_orders.csv.
5. Uses the first/last date of that snapshot as the evaluation period.
6. Prints a summary table and saves it to mcv_error_summary.csv.

Optional overrides:
    python mcv_error_metrics.py --raw "<snapshot folder>" --sim "<simulation folder>"
"""
import argparse
import re
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error

MONTHS = ["january", "february", "march", "april", "may", "june", "july",
          "august", "september", "october", "november", "december"]
# 'jan', 'feb', ... and full names -> full name
MONTH_LOOKUP = {m[:3]: m for m in MONTHS} | {m: m for m in MONTHS} | {"sept": "september"}

SCRIPT_DIR = Path(__file__).resolve().parent


def find_base() -> Path:
    """Walk up from this script until the folder holding 01_raw_data is found
    (works wherever the script sits inside ...\\market anlaysis)."""
    for folder in [SCRIPT_DIR, *SCRIPT_DIR.parents]:
        if (folder / "01_raw_data").exists():
            return folder
    return SCRIPT_DIR.parent


BASE = find_base()  # ...\market anlaysis


def month_from_path(csv_path: Path, stop_at: Path):
    """Look at the run folder name, then its parents, for a month token."""
    for folder in [csv_path.parent, *csv_path.parent.parents]:
        if folder == stop_at.parent:
            break
        for token in re.split(r"[^a-z]+", folder.name.lower()):
            if token in MONTH_LOOKUP:
                return MONTH_LOOKUP[token]
    return None


def find_snapshot(raw_dir: Path, month: str):
    for f in sorted(raw_dir.rglob("*.xls*")):
        if f.name.startswith("~$"):  # skip Excel temp files
            continue
        if month in f.name.lower():
            return f
    return None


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
    df["actual_mcv"] = pd.to_numeric(df["MCV (MW)"], errors="coerce")
    return df[["datetime", "actual_mcv"]]


def load_simulated(path):
    """Simulated MCV per time block = total accepted supply volume (MW)."""
    df = pd.read_csv(path)
    if "accepted_volume" not in df.columns:
        raise KeyError(f"'accepted_volume' column not found in {path}. Columns: {list(df.columns)}")
    df["datetime"] = pd.to_datetime(df["start_time"])
    vol = pd.to_numeric(df["accepted_volume"], errors="coerce")

    if (vol < 0).any():
        # supply = positive volumes, demand = negative volumes -> cleared volume = supply side
        vol = vol.clip(lower=0)
    # (if no negative volumes exist, all accepted volumes are summed as they are)

    out = vol.groupby(df["datetime"]).sum().reset_index()
    return out.rename(columns={"accepted_volume": "simulated_mcv"})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, default=BASE / "01_raw_data" / "IEX_market_snapshot")
    ap.add_argument("--sim", type=Path, default=BASE / "04_simulation_outputs")
    args = ap.parse_args()

    pd.set_option("display.width", 200, "display.max_columns", None,
                  "display.float_format", "{:.4f}".format)

    # runs directly in the folder = the paper's runs; subfolders (dmas, ...) hold other bidding agents
    order_files = sorted(args.sim.glob("*/market_orders.csv")) or sorted(args.sim.rglob("market_orders.csv"))
    if not order_files:
        raise SystemExit(f"No market_orders.csv found under {args.sim}")
    print(f"Found {len(order_files)} market_orders.csv file(s)\n")

    snapshot_cache, rows = {}, []

    # ---- Mean actual MCV of every snapshot in the raw folder ----
    snap_rows, all_vols = [], []
    for f in sorted(args.raw.rglob("*.xls*")):
        if f.name.startswith("~$"):  # skip Excel temp files
            continue
        try:
            a = load_actual(f)
        except Exception as e:
            print(f"[warn] could not read snapshot {f.name}: {e}")
            continue
        snapshot_cache[f] = a
        vols = a["actual_mcv"].dropna()
        all_vols.append(vols)
        snap_rows.append({
            "snapshot": f.name,
            "period": f"{a['datetime'].min().date()} to {a['datetime'].max().date()}",
            "n_obs": len(vols),
            "mean_actual_MW": vols.mean(),
        })
    if snap_rows:
        print("--- Mean actual MCV per snapshot (MW) ---")
        print(pd.DataFrame(snap_rows).to_string(index=False))
        print(f"Overall mean actual MCV (all snapshots): {pd.concat(all_vols).mean():.4f} MW\n")

    # ---- Error metrics for every run ----
    for csv_path in order_files:
        run = csv_path.parent.relative_to(args.sim).as_posix()
        month = month_from_path(csv_path, args.sim)
        if month is None:
            print(f"[skip] {run}: could not detect month from folder name")
            continue
        snap = find_snapshot(args.raw, month)
        if snap is None:
            print(f"[skip] {run}: no snapshot for '{month}' in {args.raw}")
            continue

        if snap not in snapshot_cache:
            snapshot_cache[snap] = load_actual(snap)
        actual = snapshot_cache[snap]

        # Period from the snapshot file
        start = actual["datetime"].min().normalize()
        end = actual["datetime"].max().normalize()

        df = pd.merge(actual, load_simulated(csv_path), on="datetime", how="inner").dropna()
        df = df[(df["datetime"] >= start) & (df["datetime"] < end + pd.Timedelta(days=1))]
        if df.empty:
            print(f"[skip] {run}: no overlapping timestamps with {snap.name}")
            continue

        mae = mean_absolute_error(df["actual_mcv"], df["simulated_mcv"])
        rmse = np.sqrt(mean_squared_error(df["actual_mcv"], df["simulated_mcv"]))
        mean_actual = actual["actual_mcv"].mean()  # mean of this snapshot

        rows.append({
            "run": run,
            "month": month.capitalize(),
            "snapshot": snap.name,
            "period": f"{start.date()} to {end.date()}",
            "n_obs": len(df),
            "mean_actual": mean_actual,
            "mean_simulated": df["simulated_mcv"].mean(),  # same matched period
            "MAE": mae,
            "RMSE": rmse,
            "RMSE_%_of_mean": rmse / mean_actual * 100,         # RMSE as % of mean volume
            "Pearson_r": df["actual_mcv"].corr(df["simulated_mcv"], method="pearson"),
            "MAE_%_of_mean": mae / mean_actual * 100,           # MAE as % of mean volume
            "MAE_vs_mean_%": (mae - mean_actual) / mean_actual * 100,  # signed: + above, - below mean
        })

    if not rows:
        raise SystemExit("No runs could be evaluated.")

    summary = pd.DataFrame(rows)
    print("\n--- MCV Error Metrics (MW) ---")
    print(summary.to_string(index=False))

    out = SCRIPT_DIR / "mcv_error_summary.csv"
    summary.round(2).to_csv(out, index=False)
    print(f"\nSaved: {out}")


if __name__ == "__main__":
    main()