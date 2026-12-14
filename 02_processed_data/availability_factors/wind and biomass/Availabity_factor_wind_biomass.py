# -*- coding: utf-8 -*-
"""
CEA daily renewable report (Excel) -> Wind & Biomass daily generation
-> fill missing days from the latest earlier day -> Availability factor
-> 15-minute CSVs

Install:  pip install requests pandas openpyxl

Usage:
  python re_availability.py                                   # 2026-01-01 to 2026-01-31
  python re_availability.py --start 2026-03-01 --end 2026-03-31
  python re_availability.py --debug                           # inspect one file's layout
"""

import argparse
import time
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd
import requests
from openpyxl import load_workbook

# ============================ CONFIG ============================

DEFAULT_START = date(2026, 1, 1)
DEFAULT_END   = date(2026, 1, 31)

# If the first day of the range is missing, look back up to this many days
# before --start to find a value to carry forward.
LOOKBACK_DAYS = 7

HERE      = Path(__file__).resolve().parent
OUT_DIR   = HERE / "re_data"
# CEA daily reports bundled with the project (Jan-Jul 2026); used before any download
RAW_DIR   = next(p for p in HERE.parents if (p / "01_raw_data").is_dir()) / "01_raw_data" / "CEA_daily_generation_reports"
EXCEL_DIR = OUT_DIR / "excel"

URL_TEMPLATE = (
    "https://gen-re.cea.gov.in/renewables/public/uploads/"
    "dailyReport/excel/Report-{yyyy}-{mm}-{dd}.xlsx"
)

SHEET_NAME = "Generation"
FIRST_DATA_ROW = 7            # search for "All India" from this row (as in your code)

# Installed capacity for FY 2026-27. Fill ONE option per technology:
#   CAPACITY_MW         -> converted to MU/day as MW * 24 / 1000
#   CAPACITY_MU_PER_DAY -> used directly (the denominator you divide daily MU by)
CAPACITY_MW = {"Wind": 58520.32, "Biomass": 15557.24}
CAPACITY_MU_PER_DAY = {"Wind": None, "Biomass": None}

# Column detection: scans the first HEADER_ROWS rows for a cell containing
# these words. To force a column, set its 1-based number (A=1, B=2, ...),
# e.g. {"Wind": 2, "Biomass": 5}
HEADER_ROWS = 8
HEADER_KEYWORDS = {"Wind": "wind", "Biomass": "bio"}
COLUMN_OVERRIDE = {"Wind": None, "Biomass": None}

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

# ========================= ARGUMENTS ============================

def parse_date(s):
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except ValueError:
        raise argparse.ArgumentTypeError(f"'{s}' is not a valid date, use YYYY-MM-DD")


def get_args():
    p = argparse.ArgumentParser(description="Download CEA RE reports and compute availability factors.")
    p.add_argument("--start", type=parse_date, default=DEFAULT_START,
                   help=f"start date YYYY-MM-DD (default {DEFAULT_START})")
    p.add_argument("--end", type=parse_date, default=DEFAULT_END,
                   help=f"end date YYYY-MM-DD (default {DEFAULT_END})")
    p.add_argument("--debug", action="store_true",
                   help="print layout of the first downloaded file and exit")
    args = p.parse_args()
    if args.start > args.end:
        p.error("--start must be on or before --end")
    return args

# ========================= 1. DOWNLOAD ==========================

def daterange(start, end):
    d = start
    while d <= end:
        yield d
        d += timedelta(days=1)


def download_one(d):
    """Download one day's report. Returns the file path, or None if unavailable."""
    url = URL_TEMPLATE.format(yyyy=d.year, mm=f"{d.month:02d}", dd=f"{d.day:02d}")
    path = EXCEL_DIR / f"Report-{d.isoformat()}.xlsx"

    if path.exists() and path.stat().st_size > 1000:
        return path

    # bundled copy in 01_raw_data (named "Report-YYYY-MM-DD (1).xlsx" or "Report-YYYY-MM-DD.xlsx")
    for local in sorted(RAW_DIR.glob(f"Report-{d.isoformat()}*.xlsx")):
        if local.stat().st_size > 1000:
            return local

    for attempt in range(3):
        try:
            r = requests.get(url, headers=HEADERS, timeout=60)
            if r.status_code == 200 and r.content[:2] == b"PK":   # xlsx = zip
                path.write_bytes(r.content)
                print(f"Downloaded {path.name}")
                return path
            print(f"{d}: HTTP {r.status_code} (not available)")
            return None
        except requests.RequestException as e:
            print(f"{d}: attempt {attempt + 1} failed: {e}")
            time.sleep(2)
    return None


def download_files(start, end):
    EXCEL_DIR.mkdir(parents=True, exist_ok=True)
    paths = {}
    for d in daterange(start, end):
        p = download_one(d)
        if p:
            paths[d] = p
        time.sleep(0.3)

    # If the first day is missing, find the latest earlier day to carry forward
    if start not in paths:
        for i in range(1, LOOKBACK_DAYS + 1):
            d = start - timedelta(days=i)
            p = download_one(d)
            if p:
                print(f"{start} missing: using {d} as the starting value")
                paths[d] = p
                break
            time.sleep(0.3)
        else:
            print(f"No report found in the {LOOKBACK_DAYS} days before {start}")
    return paths

# ========================= 2. EXTRACT ===========================

def find_columns(ws):
    """Return {tech: column_number} using overrides or header keywords."""
    cols = {}
    for tech, kw in HEADER_KEYWORDS.items():
        if COLUMN_OVERRIDE.get(tech):
            cols[tech] = COLUMN_OVERRIDE[tech]
            continue
        found = None
        for r in range(1, HEADER_ROWS + 1):
            for c in range(1, ws.max_column + 1):
                v = ws.cell(row=r, column=c).value
                if v and kw in str(v).lower():
                    found = c
                    break
            if found:
                break
        cols[tech] = found
    return cols


def find_all_india_row(ws):
    for r in range(FIRST_DATA_ROW, ws.max_row + 1):
        label = ws.cell(row=r, column=1).value
        if label and "all india" in str(label).lower():
            return r
    return None


def extract_all(paths):
    rows = []
    for d, path in sorted(paths.items()):
        try:
            wb = load_workbook(path, data_only=True, read_only=True)
            ws = wb[SHEET_NAME]
            cols = find_columns(ws)
            row_num = find_all_india_row(ws)

            rec = {"Date": pd.Timestamp(d), "Source File": path.name}
            for tech in HEADER_KEYWORDS:
                val = None
                if row_num is None:
                    print(f"All India row not found: {path.name}")
                elif cols[tech] is None:
                    print(f"{tech} column not found: {path.name}")
                else:
                    val = ws.cell(row=row_num, column=cols[tech]).value
                rec[f"{tech} Generation (MU)"] = pd.to_numeric(val, errors="coerce")
            rows.append(rec)
            wb.close()
        except Exception as e:
            print(f"Error reading {path.name}: {e}")
    return pd.DataFrame(rows)

# ===================== 2b. FILL MISSING DAYS ====================

def fill_missing_days(df, start, end):
    """Reindex to every day in the range and carry the latest earlier value forward."""
    gen_cols = [f"{t} Generation (MU)" for t in HEADER_KEYWORDS]

    df = df.set_index("Date").sort_index()
    first = min(pd.Timestamp(start), df.index.min())
    full_index = pd.date_range(first, pd.Timestamp(end), freq="D", name="Date")
    df = df.reindex(full_index)

    # A day counts as "filled" if any generation value is missing before filling
    # (no file for that day, or the value could not be read)
    df["Filled"] = df[gen_cols].isna().any(axis=1)
    df[gen_cols] = df[gen_cols].ffill()

    # Drop the look-back day(s) that were only used as a starting value
    df = df.loc[pd.Timestamp(start):pd.Timestamp(end)]

    filled_days = df.index[df["Filled"]]
    if len(filled_days):
        print(f"\nFilled {len(filled_days)} missing day(s) from the latest earlier day:")
        print(", ".join(d.strftime("%Y-%m-%d") for d in filled_days))

    still_empty = df.index[df[gen_cols].isna().any(axis=1)]
    if len(still_empty):
        print(f"\nWARNING: no earlier data available for {len(still_empty)} day(s) "
              f"(starting {still_empty[0]:%Y-%m-%d}); they stay blank.")

    return df.reset_index()

# ===================== 3. AVAILABILITY FACTOR ===================

def capacity_mu_per_day(tech):
    if CAPACITY_MU_PER_DAY.get(tech) is not None:
        return CAPACITY_MU_PER_DAY[tech]
    if CAPACITY_MW.get(tech) is not None:
        return CAPACITY_MW[tech] * 24 / 1000
    raise ValueError(
        f"Set CAPACITY_MW['{tech}'] or CAPACITY_MU_PER_DAY['{tech}'] in CONFIG."
    )


def add_availability_factor(df):
    for tech in HEADER_KEYWORDS:
        cap = capacity_mu_per_day(tech)
        df[f"{tech} Availability Factor"] = df[f"{tech} Generation (MU)"] / cap
    return df

# ======================= 4. 15-MIN CSVs =========================

def make_15min(df_daily, start, end, tag):
    ts = pd.date_range(
        start=pd.Timestamp(start),
        end=pd.Timestamp(end) + pd.Timedelta(hours=23, minutes=45),
        freq="15min",
    )
    base = pd.DataFrame({"ts": ts})
    base["Date"] = base["ts"].dt.normalize()
    # portable version of "%#m/%#d/%Y %#H:%M"
    base["timestamp"] = base["ts"].apply(
        lambda t: f"{t.month}/{t.day}/{t.year} {t.hour}:{t.minute:02d}"
    )
    for tech in HEADER_KEYWORDS:
        col = f"{tech} Availability Factor"
        out = base.merge(df_daily[["Date", col]], on="Date", how="left")
        out = out[["timestamp", col]].rename(columns={col: "Availability factor"})
        fname = OUT_DIR / f"{tech}_availability_15min_{tag}.csv"
        out.to_csv(fname, index=False, float_format="%.2f")
        print(f"Saved {fname} ({len(out)} rows)")

# ============================ MAIN ==============================

def debug(paths):
    path = sorted(paths.values())[0]
    wb = load_workbook(path, data_only=True, read_only=True)
    print("Sheets:", wb.sheetnames)
    ws = wb[SHEET_NAME]
    print(f"--- First 12 rows of '{SHEET_NAME}' in {path.name} ---")
    for r, row in enumerate(ws.iter_rows(min_row=1, max_row=12, values_only=True), 1):
        print(r, row)
    print("Detected columns:", find_columns(ws))
    ar = find_all_india_row(ws)
    print("All India row:", ar)
    if ar:
        print([c.value for c in ws[ar]])
    wb.close()


def main():
    args = get_args()
    start, end = args.start, args.end
    tag = f"{start:%Y%m%d}_{end:%Y%m%d}"
    print(f"Date range: {start} to {end}")

    paths = download_files(start, end)
    if not paths:
        print("No files downloaded. Check dates / network.")
        return

    if args.debug:
        debug(paths)
        return

    df = extract_all(paths)
    df = fill_missing_days(df, start, end)
    df = add_availability_factor(df)

    daily_out = OUT_DIR / f"Daily_Wind_Biomass_Availability_{tag}.xlsx"
    df.to_excel(daily_out, index=False)
    print("\nDays in output:", len(df))
    print(df.head())
    print("Saved to:", daily_out)

    make_15min(df, start, end, tag)


if __name__ == "__main__":
    main()