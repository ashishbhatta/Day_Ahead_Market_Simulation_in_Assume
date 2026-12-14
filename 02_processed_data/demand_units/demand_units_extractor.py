# -*- coding: utf-8 -*-
"""
IEX aggregate demand -> 10 demand units, one output file per month.

Reads every CSV in the raw folder, so new files are picked up automatically.
Data from all files is combined, duplicates are removed, and the result is split
by calendar month (a file covering Jun-Jul gives two outputs, and two files
covering the same month are merged into one).

Install:  pip install pandas plotly      (plotly is optional, for the plots)
Run:      python demand_units_extractor.py
          python demand_units_extractor.py --no-plot
"""

import argparse
from pathlib import Path

import pandas as pd

# ============================ CONFIG ============================

# project folder = first parent that contains 01_raw_data (works wherever the project is placed)
BASE_DIR = next(p for p in Path(__file__).resolve().parents if (p / "01_raw_data").is_dir())
RAW_DIR  = BASE_DIR / "01_raw_data" / "IEX_scraped_aggregate_demand_supply"
OUT_DIR  = BASE_DIR / "02_processed_data" / "demand_units"
CSV_DIR  = OUT_DIR / "output"     # demand_df_YYYY-MM.csv
PLOT_DIR = OUT_DIR / "plots"      # demand_plot_YYYY-MM.html

PRICE_COL  = "Price (in Rs./MWh)"
DEMAND_COL = "Buy / Demand (in MW)"
REQUIRED   = ["Date", "Time Block", PRICE_COL, DEMAND_COL]

# ========================== 1. LOAD RAW =========================

def parse_datetime(date_s, start_s):
    """Dates come as d/m/Y or d-m-Y. Unify the separator, then parse."""
    date_s = date_s.astype(str).str.strip().str.replace("-", "/", regex=False)
    text = date_s + " " + start_s
    dt = pd.to_datetime(text, format="%d/%m/%Y %H:%M", errors="coerce")
    # fallback for any year-first dates (Y/m/d)
    bad = dt.isna()
    if bad.any():
        dt[bad] = pd.to_datetime(text[bad], format="%Y/%m/%d %H:%M", errors="coerce")
    return dt


def load_file(path):
    df = pd.read_csv(path)
    df.columns = [c.strip() for c in df.columns]

    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        print(f"  SKIPPED {path.name}: missing columns {missing}")
        return None

    # "00:00 - 00:15" -> start time "00:00"
    start = df["Time Block"].astype(str).str.split("-", n=1, expand=True)[0].str.strip()
    df["datetime"] = parse_datetime(df["Date"], start)

    n_bad = df["datetime"].isna().sum()
    if n_bad:
        print(f"  WARNING {path.name}: {n_bad} rows with unreadable date/time were dropped")
        df = df.dropna(subset=["datetime"])

    return df[["datetime", PRICE_COL, DEMAND_COL]]


def load_all():
    files = sorted(f for f in RAW_DIR.glob("*.csv") if not f.name.startswith("~"))
    if not files:
        raise SystemExit(f"No CSV files found in {RAW_DIR}")

    frames = []
    for f in files:
        print(f"Reading {f.name}")
        d = load_file(f)
        if d is not None:
            frames.append(d)
    if not frames:
        raise SystemExit("No usable files found.")

    data = pd.concat(frames, ignore_index=True)
    before = len(data)
    data = data.drop_duplicates(subset=["datetime", PRICE_COL], keep="last")
    if len(data) < before:
        print(f"Removed {before - len(data)} duplicate rows (overlapping files)")
    return data

# ======================= 2. BUILD DEMAND UNITS ==================

def build_demand_units(month_df):
    """Price-ladder cumulative demand -> demand per price band (Demand_1 ... Demand_n)."""
    pivot = month_df.pivot_table(index="datetime", columns=PRICE_COL, values=DEMAND_COL)
    pivot.columns.name = None
    pivot = pivot.sort_index(axis=1)
    cols = list(pivot.columns)

    units = pd.DataFrame(index=pivot.index)
    for i, col in enumerate(cols):
        if i < len(cols) - 1:
            units[f"Demand_{i + 1}"] = (pivot[col] - pivot[cols[i + 1]]).abs().round(2)
        else:  # last column: value minus 0
            units[f"Demand_{i + 1}"] = pivot[col].abs().round(2)
    return units

# ============================ 3. PLOT ===========================

def save_plot(units, label):
    try:
        import plotly.express as px
    except ImportError:
        print("  (plotly not installed, skipping plot)")
        return
    fig = px.line(units, x=units.index, y=units.columns,
                  title=f"Demand units vs time ({label})")
    fig.update_layout(xaxis_title="Date and Time",
                      yaxis_title="Demand (MW)",
                      hovermode="x unified")
    out = PLOT_DIR / f"demand_plot_{label}.html"
    fig.write_html(out)
    print(f"  Plot: {out.name}")

# ============================ MAIN ==============================

def main():
    ap = argparse.ArgumentParser(description="Create monthly demand-unit files from IEX raw data.")
    ap.add_argument("--no-plot", action="store_true", help="skip the HTML plots")
    args = ap.parse_args()

    CSV_DIR.mkdir(parents=True, exist_ok=True)
    PLOT_DIR.mkdir(parents=True, exist_ok=True)

    data = load_all()
    data["month"] = data["datetime"].dt.to_period("M")

    print()
    for period, month_df in data.groupby("month"):
        label = str(period)                      # e.g. 2026-01
        units = build_demand_units(month_df)

        expected = period.days_in_month * 96
        note = "" if len(units) == expected else f"  (expected {expected} for a full month)"
        out = CSV_DIR / f"demand_df_{label}.csv"
        units.to_csv(out)
        print(f"{label}: {len(units)} intervals, {units.shape[1]} units -> {out.name}{note}")

        if not args.no_plot:
            save_plot(units, label)

    print("\nDone. Output in:", OUT_DIR)


if __name__ == "__main__":
    main()