"""Price duration curves + duration statistics from the snapshot Excel and market_orders.csv files.

Place this file anywhere inside ...\\market anlaysis (e.g.
05_analysis\\Price_duration plot _and_analysis) and run:

    python price_duration_analysis.py

What it does
------------
1. Finds every 'market_orders.csv' under  ..\\04_simulation_outputs  (recursive) and the
   matching month's snapshot in  ..\\01_raw_data\\IEX_market_snapshot  (same logic as
   mcp_error_metrics.py: the month is read from the run's folder name).
2. Simulated MCP = accepted_price per time block (market_orders.csv);
   actual MCP    = 'MCP (Rs/MWh) *' (snapshot). Period = first to last date of the snapshot.
3. Draws one price duration curve per run (figures\\Price_Duration_Curve_<run>.pdf/.png).
   For the 'nostorage' runs it also saves the paper's file names, e.g.
   Price_Duration_Curve_January_2026.pdf.
4. Statistics (saved to CSV, 2 decimals):
     - min / max / mean / number of distinct MCP values
     - share of blocks on the low plateau (default 2,217 INR/MWh +/- 1 %)
     - share of blocks in the high-price band (default 5,900-6,200 INR/MWh)
     - share of blocks at the top of the simulated range (e.g. 9,947.5)
     - share of actual blocks at the price cap (default 10,000)
     - the 5 most frequent simulated prices of every run (to confirm the plateaus)
5. Prints a draft of the results paragraph with the numbers filled in
   (from the 'nostorage' runs of January and June).

Options:
    python price_duration_analysis.py --low 2217 --tol 0.01 --band 5900 6200 --cap 10000
    python price_duration_analysis.py --copy-to "<paper images folder>"   (paper-named PDFs only;
        existing files are first moved to <images>/old_<date>/)
    python price_duration_analysis.py --raw "<snapshot folder>" --sim "<simulation folder>"
"""
import argparse
import re
import shutil
from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

MONTHS = ["january", "february", "march", "april", "may", "june", "july",
          "august", "september", "october", "november", "december"]
MONTH_LOOKUP = {m[:3]: m for m in MONTHS} | {m: m for m in MONTHS} | {"sept": "september"}

SCRIPT_DIR = Path(__file__).resolve().parent
FIG = SCRIPT_DIR / "figures"

SIM_COLOR, ACT_COLOR = "#ff7f0e", "#1f77b4"
plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
    "font.size": 13,
    "axes.labelsize": 14,
    "axes.labelweight": "bold",
    "legend.fontsize": 13,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.color": "#e6e6e6",
    "grid.linewidth": 0.8,
    "savefig.bbox": "tight",
    "pdf.fonttype": 42,
})
kfmt = FuncFormatter(lambda v, _: f"{v / 1000:g}k" if v else "0")


# ---------------------------------------------------------------- locating files
def find_base() -> Path:
    """Walk up from this script until the folder holding 01_raw_data is found."""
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


# ---------------------------------------------------------------- loading
def load_actual(path):
    """Actual MCP series (index = block start time) from the snapshot Excel."""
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
    return df.set_index("datetime")["actual_mcp"].dropna()


def load_simulated(path, start, end):
    """Simulated MCP series (index = block start time) from market_orders.csv, within the period."""
    df = pd.read_csv(path)
    df["datetime"] = pd.to_datetime(df["start_time"])
    s = df.groupby("datetime")["accepted_price"].first().dropna()
    return s[(s.index >= start) & (s.index < end + pd.Timedelta(days=1))]


# ---------------------------------------------------------------- figure
def safe(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", name).strip("_")


def fig_duration(sim, act, fnames):
    fig, ax = plt.subplots(figsize=(4.0, 2.9))  # half text-width
    for s, c, lab in [(sim, SIM_COLOR, "Simulated MCP"), (act, ACT_COLOR, "Actual IEX MCP")]:
        v = s.dropna().sort_values(ascending=False).values
        x = (pd.RangeIndex(len(v)) + 1) / len(v) * 100
        ax.plot(x, v, color=c, lw=1.5, label=lab)
    top = max(10500, max(sim.max(), act.max()) * 1.05)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, top)
    ax.set_yticks(range(0, int(top), 2000))
    ax.set_xticks(range(0, 101, 20))
    ax.set_xlabel("Duration (%)", fontweight="normal")
    ax.set_ylabel("MCP (INR/MWh)")
    ax.yaxis.set_major_formatter(kfmt)
    ax.legend(loc="upper right", frameon=False, handlelength=1.5,
              prop={"family": "serif", "weight": "normal", "size": 10})   # Times New Roman (font.serif)
    FIG.mkdir(parents=True, exist_ok=True)
    for name in fnames:
        fig.savefig(FIG / f"{name}.pdf")
        fig.savefig(FIG / f"{name}.png", dpi=200)
        print("  wrote", name)
    plt.close(fig)


# ---------------------------------------------------------------- statistics
def share_between(s, lo, hi):
    return ((s >= lo) & (s <= hi)).sum() / len(s) * 100


def basic_stats(s):
    return {"min": s.min(), "max": s.max(), "mean": s.mean(), "distinct_values": s.nunique(), "blocks": len(s)}


def top_values(s, n=5):
    top = s.round(0).value_counts(normalize=True).head(n) * 100
    return ",  ".join(f"{p:,.0f} ({v:.1f}%)" for p, v in top.items())


def paragraph(j, u, low, band, cap):
    """j, u = dicts of shares for January / June (from the nostorage runs)."""
    sim_top = max(j["sim_top_value"], u["sim_top_value"])
    return (
        f"The simulated MCP stays on two plateaus: about {low:,.0f} INR/MWh "
        f"({j['low']:.1f}% of the blocks in January and {u['low']:.1f}% in June) and "
        f"{band[0]:,.0f}\u2013{band[1]:,.0f} INR/MWh ({j['band']:.1f}% and {u['band']:.1f}%). "
        f"The simulated MCP reaches the top of the price range ({sim_top:,.1f} INR/MWh) in only "
        f"{j['sim_top']:.1f}% of the blocks in January and {u['sim_top']:.1f}% in June, whereas the actual "
        f"MCP is at the price cap of {cap:,.0f} INR/MWh in {j['act_cap']:.1f}% and {u['act_cap']:.1f}% "
        f"of the blocks."
    )


def copy_to(images: Path, files):
    backup = images / f"old_{date.today():%Y-%m-%d}"
    backup.mkdir(exist_ok=True)
    for name in files:
        src, target = FIG / f"{name}.pdf", images / f"{name}.pdf"
        if target.exists() and not (backup / target.name).exists():
            shutil.move(str(target), backup / target.name)
        shutil.copy2(src, target)
        print("  copied", target.name)
    print(f"old versions are in {backup}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw", type=Path, default=BASE / "01_raw_data" / "IEX_market_snapshot")
    ap.add_argument("--sim", type=Path, default=BASE / "04_simulation_outputs")
    ap.add_argument("--copy-to", type=Path, help="paper images folder to copy the paper-named PDFs into")
    ap.add_argument("--low", type=float, default=2217, help="low plateau price, INR/MWh (default 2217)")
    ap.add_argument("--tol", type=float, default=0.01, help="relative tolerance around the plateau (default 0.01 = 1%%)")
    ap.add_argument("--band", type=float, nargs=2, default=(5900, 6200), metavar=("LO", "HI"),
                    help="high-price band, INR/MWh (default 5900 6200)")
    ap.add_argument("--cap", type=float, default=10000, help="IEX price cap, INR/MWh (default 10000)")
    args = ap.parse_args()
    band = tuple(args.band)

    # runs directly in the folder = the paper's runs; subfolders (dmas, ...) hold other bidding agents
    order_files = sorted(args.sim.glob("*/market_orders.csv")) or sorted(args.sim.rglob("market_orders.csv"))
    if not order_files:
        raise SystemExit(f"No market_orders.csv found under {args.sim}")
    print(f"Found {len(order_files)} market_orders.csv file(s)\n")

    actual_cache, sim_rows, act_rows, nostorage, paper_files = {}, [], {}, {}, []
    freq_lines = []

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

        if snap not in actual_cache:
            actual_cache[snap] = load_actual(snap)
        act = actual_cache[snap]
        start, end = act.index.min().normalize(), act.index.max().normalize()  # period from the snapshot
        sim = load_simulated(csv_path, start, end)
        if sim.empty:
            print(f"[skip] {run}: no simulated blocks inside {start.date()} to {end.date()}")
            continue

        # ---- statistics
        sim_top = sim.max()
        low_share = share_between(sim, args.low * (1 - args.tol), args.low * (1 + args.tol))
        band_share = share_between(sim, *band)
        top_share = share_between(sim, sim_top - 0.5, sim_top + 0.5)
        act_cap_share = share_between(act, args.cap - 0.5, float("inf"))

        sim_rows.append({
            "run": run, "month": month.capitalize(), "period": f"{start.date()} to {end.date()}",
            **basic_stats(sim),
            f"share_at_{args.low:g}_pm{args.tol * 100:g}%": low_share,
            f"share_{band[0]:g}-{band[1]:g}": band_share,
            "share_at_run_max": top_share,
        })
        act_rows[snap] = {
            "snapshot": snap.name, "month": month.capitalize(), "period": f"{start.date()} to {end.date()}",
            **basic_stats(act), f"share_at_cap_{args.cap:g}": act_cap_share,
        }
        freq_lines.append(f"  {run}: {top_values(sim)}")

        # ---- figure (paper names for the no-storage runs)
        names = [f"Price_Duration_Curve_{safe(run)}"]
        if "nostorage" in run.lower():
            paper = f"Price_Duration_Curve_{month.capitalize()}_2026"
            names.append(paper)
            paper_files.append(paper)
            nostorage[month] = {"low": low_share, "band": band_share, "sim_top": top_share,
                                "sim_top_value": sim_top, "act_cap": act_cap_share}
        fig_duration(sim, act, names)

    if not sim_rows:
        raise SystemExit("No runs could be evaluated.")

    pd.set_option("display.width", 250, "display.max_columns", None, "display.float_format", "{:.2f}".format)
    sim_df, act_df = pd.DataFrame(sim_rows), pd.DataFrame(list(act_rows.values()))

    print("\n--- ACTUAL MCP per snapshot (INR/MWh; shares in % of 15-min blocks) ---")
    print(act_df.to_string(index=False))
    print("\n--- SIMULATED MCP per run ---")
    print(sim_df.to_string(index=False))
    print("\nMost frequent simulated MCP values per run (rounded to 1 INR/MWh) - check the plateaus here:")
    print("\n".join(freq_lines))

    if "january" in nostorage and "june" in nostorage:
        print("\n--- Draft text (from the no-storage runs of January and June) ---")
        print(paragraph(nostorage["january"], nostorage["june"], args.low, band, args.cap))
    else:
        print("\n[info] draft paragraph skipped: needs 'nostorage' runs for both January and June.")

    sim_df.round(2).to_csv(SCRIPT_DIR / "duration_stats_simulated.csv", index=False)
    act_df.round(2).to_csv(SCRIPT_DIR / "duration_stats_actual.csv", index=False)
    print(f"\nSaved CSVs and figures in: {SCRIPT_DIR}")

    if args.copy_to and paper_files:
        copy_to(args.copy_to, paper_files)


if __name__ == "__main__":
    main()