"""Draw the paper's result figures from the simulation outputs (matplotlib).

Usage (after run_simulations.py, all six cases):
    python plot_figures.py                        -> 04_simulation_outputs/figures/*.pdf and *.png
    python plot_figures.py --copy-to "<paper images folder>"
        also copies the PDFs into the paper's images folder under the file names used in
        Electricity.tex; existing files there are first moved to <images>/old_<date>/.

Figures (file names as in Electricity.tex):
    MCP_Jan.pdf, MCP_June.pdf          simulated (no-storage run) vs actual MCP, one week
    MCV_January.pdf, MCV_June.pdf      simulated vs actual market clearing volume, one week
    Price_Duration_Curve_January_2026.pdf, Price_Duration_Curve_June_2026.pdf
    Actual_dispatch_PSH_Jan.pdf, SOC_PSH_Jan.pdf, Actual_dispatch_PSH_June.pdf, SOC_PSH_June.pdf,
    Actual_dispatch_BESS_4hr_Jan.pdf, SOC_BESS_4hr_Jan.pdf,
    Actual_dispatch_BESS_4hr_June.pdf, SOC_BESS_4hr_June.pdf

Needs only pandas + matplotlib (no ASSUME), e.g. the Anaconda base environment.
"""

import argparse
import shutil
from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

HERE = Path(__file__).resolve().parent
# project folder = first parent containing 04_simulation_outputs (works wherever the project is placed)
ROOT = next(p for p in HERE.parents if (p / "04_simulation_outputs").is_dir())
OUT = ROOT / "04_simulation_outputs"   # ASSUME results (<case>_iex_dam) and summaries
FIG = OUT / "figures"
ACTUAL_DIR = ROOT / "01_raw_data" / "IEX_actual_MCP_MCV"   # actual IEX MCP and MCV (15-min)
ACTUAL_FILES = {"jan": "Jan actual MCP and MCV.csv", "jun": "June actual MCP and MCV.csv"}
MONTHS = {"jan": ("2026-01-01", "2026-02-01"), "jun": ("2026-06-01", "2026-07-01")}
# one week shown in the MCP and MCV figures (same week for price and volume)
WEEKS = {"jan": ("2026-01-14", "2026-01-21"), "jun": ("2026-06-14", "2026-06-21")}
NAMES = {"jan": ("Jan", "January"), "jun": ("June", "June")}
PLANTS = {"psh": ("Storage Nepal", "PSH"), "bess": ("BESS Nepal", "BESS_4hr")}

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


# ---------------------------------------------------------------- data
def month_slots(m):
    a, b = (pd.Timestamp(x) for x in MONTHS[m])
    return pd.date_range(a, b - pd.Timedelta("15min"), freq="15min")


def simulated_market(m):
    """MCP and cleared volume of the no-storage run, calendar month."""
    meta = pd.read_csv(OUT / f"iex2026_{m}_nostorage_iex_dam" / "market_meta.csv", parse_dates=["product_start"])
    g = meta.groupby("product_start")
    return pd.DataFrame({"mcp": g["price"].first(), "mcv": g["supply_volume"].first()}).reindex(month_slots(m))


def actual_market(m):
    x = pd.read_csv(ACTUAL_DIR / ACTUAL_FILES[m], parse_dates=["DateTime"]).set_index("DateTime")
    num = lambda s: pd.to_numeric(s.astype(str).str.replace(",", ""), errors="coerce")  # noqa: E731
    return pd.DataFrame({"mcp": num(x.iloc[:, 0]), "mcv": num(x.iloc[:, 1])}).reindex(month_slots(m))


def storage_dispatch(m, plant):
    unit = PLANTS[plant][0]
    ud = pd.read_csv(OUT / f"iex2026_{m}_{plant}_iex_dam" / "unit_dispatch.csv", parse_dates=["time"])
    ud = ud[ud["unit"] == unit].set_index("time").sort_index()
    ud = ud[~ud.index.duplicated(keep="last")]
    slots = month_slots(m)
    power = ud["power"].reindex(slots).fillna(0.0)
    soc_idx = slots.append(pd.DatetimeIndex([slots[-1] + pd.Timedelta("15min")]))
    soc = ud["soc"].reindex(soc_idx).ffill() * 100
    st = pd.read_csv(HERE / f"iex2026_{m}_{plant}" / "storage_units.csv").iloc[0]
    return power, soc, float(st["min_soc"]) * 100, float(st["max_soc"]) * 100


# ---------------------------------------------------------------- plotting helpers
def wide_axes():
    """Full text-width figure."""
    fig, ax = plt.subplots(figsize=(7, 2.3))
    return fig, ax


def half_axes():
    """Half text-width figure (the two price-duration curves are placed side by side)."""
    fig, ax = plt.subplots(figsize=(4.0, 2.9))
    return fig, ax


def top_legend(ax, ncol=2, size=10):
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=ncol, frameon=False,
              handlelength=1.5, columnspacing=1.2,
              prop={"family": "serif", "weight": "normal", "size": size})   # Times New Roman (font.serif)


def day_axis(ax, start, end, every=1):
    ax.set_xlim(pd.Timestamp(start), pd.Timestamp(end))
    ax.xaxis.set_major_locator(mdates.DayLocator(interval=every))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{mdates.num2date(v):%b} {mdates.num2date(v).day}"))


def save(fig, name):
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / f"{name}.pdf")
    fig.savefig(FIG / f"{name}.png", dpi=200)
    plt.close(fig)
    print("  wrote", name)


# ---------------------------------------------------------------- figures
def fig_week(m, col, ylabel, fname):
    sim, act = simulated_market(m), actual_market(m)
    a, b = WEEKS[m]
    s, t = sim.loc[a:b, col], act.loc[a:b, col]
    label = "MCP" if col == "mcp" else "MCV"
    fig, ax = wide_axes()
    ax.plot(s.index, s.values, color=SIM_COLOR, lw=1.4, drawstyle="steps-post", label=f"Simulated {label}")
    ax.plot(t.index, t.values, color=ACT_COLOR, lw=1.3, label=f"Actual {label}")
    ax.set_ylabel(ylabel)
    ax.yaxis.set_major_formatter(kfmt)
    if col == "mcp":
        ax.set_ylim(0, 10500)
        ax.set_yticks(range(0, 10001, 2000))
    else:
        ax.set_ylim(0, None)
    day_axis(ax, a, b)
    top_legend(ax)
    save(fig, fname)


def fig_duration(m, fname):
    sim, act = simulated_market(m)["mcp"], actual_market(m)["mcp"]
    fig, ax = half_axes()
    for s, c, lab in [(sim, SIM_COLOR, "Simulated MCP"), (act, ACT_COLOR, "Actual IEX MCP")]:
        v = s.dropna().sort_values(ascending=False).values
        x = (pd.RangeIndex(len(v)) + 1) / len(v) * 100
        ax.plot(x, v, color=c, lw=1.5, label=lab)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 10500)
    ax.set_yticks(range(0, 10001, 2000))
    ax.set_xticks(range(0, 101, 20))
    ax.set_xlabel("Duration (%)", fontweight="normal")
    ax.set_ylabel("MCP (INR/MWh)")
    ax.yaxis.set_major_formatter(kfmt)
    ax.legend(loc="upper right", frameon=False, handlelength=1.5,
              prop={"family": "serif", "weight": "normal", "size": 10})   # Times New Roman (font.serif)
    save(fig, fname)


def fig_storage(m, plant):
    power, soc, smin, smax = storage_dispatch(m, plant)
    tag, mon = PLANTS[plant][1], NAMES[m][0]
    a, b = MONTHS[m]
    every = 5

    fig, ax = wide_axes()
    ax.plot(power.index, power.values, color=SIM_COLOR, lw=0.9, drawstyle="steps-post")
    ax.axhline(0, color="#999999", lw=0.8)
    ax.set_ylim(-110, 110)
    ax.set_yticks([-100, -50, 0, 50, 100])
    ax.set_ylabel("Dispatch (MW)")
    ax.text(1.005, 0.97, "discharge", transform=ax.transAxes, fontsize=11, va="top", color="#555555")
    ax.text(1.005, 0.03, "charge", transform=ax.transAxes, fontsize=11, va="bottom", color="#555555")
    day_axis(ax, a, b, every)
    save(fig, f"Actual_dispatch_{tag}_{mon}")

    fig, ax = wide_axes()
    ax.plot(soc.index, soc.values, color=ACT_COLOR, lw=1.3, drawstyle="steps-post", label="State of charge")
    ax.axhline(smin, color="#777777", lw=1, ls="--", label=f"SOC limits ({smin:g}% and {smax:g}%)")
    ax.axhline(smax, color="#777777", lw=1, ls="--")
    ax.set_ylim(0, 105)
    ax.set_ylabel("State of Charge (%)")
    day_axis(ax, a, b, every)
    top_legend(ax)
    save(fig, f"SOC_{tag}_{mon}")


def copy_to(images: Path):
    backup = images / f"old_{date.today():%Y-%m-%d}"
    backup.mkdir(exist_ok=True)
    for pdf in sorted(FIG.glob("*.pdf")):
        target = images / pdf.name
        if target.exists() and not (backup / pdf.name).exists():
            shutil.move(str(target), backup / pdf.name)
        shutil.copy2(pdf, target)
        print("  copied", pdf.name)
    print(f"old versions are in {backup}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--copy-to", type=Path, help="paper images folder to copy the PDFs into")
    args = ap.parse_args()
    for m in ("jan", "jun"):
        short, long_ = NAMES[m]
        fig_week(m, "mcp", "Price (INR/MWh)", f"MCP_{short}")
        fig_week(m, "mcv", "Volume (MW)", f"MCV_{long_}")
        fig_duration(m, f"Price_Duration_Curve_{long_}_2026")
        for plant in PLANTS:
            fig_storage(m, plant)
    if args.copy_to:
        copy_to(args.copy_to)


if __name__ == "__main__":
    main()
