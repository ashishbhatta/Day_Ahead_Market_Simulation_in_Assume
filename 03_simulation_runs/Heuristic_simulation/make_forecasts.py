"""Build the storage plants' price forecast from the simulated no-storage market.

For each month the simulated MCP of the no-storage run (04_simulation_outputs/iex2026_<m>_nostorage_iex_dam)
becomes forecasts_df.csv (column price_EOM) of iex2026_<m>_psh and iex2026_<m>_bess, so the
storage agent forecasts the market it actually trades in.

Slots of the simulation index that have no simulated price (the padded hours before the month
and the final slot) take the nearest simulated price. The previous forecast is kept as
forecasts_df_actual_mcp.csv.
"""

from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
# project folder = first parent containing 04_simulation_outputs (works wherever the project is placed)
ROOT = next(p for p in HERE.parents if (p / "04_simulation_outputs").is_dir())
OUT = ROOT / "04_simulation_outputs"   # ASSUME results (<case>_iex_dam) and summaries
MONTHS = ["jan", "jun"]


def main():
    for m in MONTHS:
        meta = pd.read_csv(
            OUT / f"iex2026_{m}_nostorage_iex_dam" / "market_meta.csv",
            parse_dates=["product_start"],
        )
        sim = meta.groupby("product_start")["price"].first().sort_index()
        for plant in ("psh", "bess"):
            folder = HERE / f"iex2026_{m}_{plant}"
            fc_path = folder / "forecasts_df.csv"
            backup = folder / "forecasts_df_actual_mcp.csv"
            if not backup.exists():
                fc_path.rename(backup)
            index = pd.read_csv(backup, index_col=0, parse_dates=True).index
            fc = sim.reindex(index).ffill().bfill()
            n_filled = int(sim.reindex(index).isna().sum())
            out = pd.DataFrame({"price_EOM": fc.values}, index=index)
            out.index.name = "datetime"
            out.to_csv(fc_path, date_format="%Y-%m-%d %H:%M:%S")
            month = fc[fc.index.month == {"jan": 1, "jun": 6}[m]]
            print(
                f"{folder.name}: {len(index)} slots, {n_filled} filled from nearest, "
                f"calendar-month mean {month.mean():.2f} INR/MWh ({len(month)} slots)"
            )


if __name__ == "__main__":
    main()
