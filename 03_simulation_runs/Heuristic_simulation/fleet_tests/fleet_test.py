"""Run a January no-storage market with one candidate fleet and score it against actual IEX MCP.

Usage:  python fleet_test.py <folder>      (one fleet per call, to keep memory low)
        python fleet_test.py --score         (score all folders that have results)
"""

import logging
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ACTUAL = HERE.parent / "iex2026_jan_psh" / "forecasts_df_actual_mcp.csv"
MONTH = ("2026-01-01", "2026-01-31 23:45")
logging.basicConfig(level=logging.ERROR)


def run(folder: str) -> None:
    from assume import World
    from assume.scenario.loader_csv import load_scenario_folder

    world = World(database_uri=None, export_csv_path=str(HERE / "outputs"))
    load_scenario_folder(world, inputs_path=str(HERE), scenario=folder, study_case="iex_dam")
    world.run()


def score() -> pd.DataFrame:
    actual = pd.read_csv(ACTUAL, index_col=0, parse_dates=True)["price_EOM"].loc[MONTH[0] : MONTH[1]]
    spread = lambda s: (s.groupby(s.index.date).max() - s.groupby(s.index.date).min()).mean()
    rows = []
    for meta in sorted((HERE / "outputs").glob("*_iex_dam/market_meta.csv")):
        sim = (
            pd.read_csv(meta, parse_dates=["product_start"])
            .groupby("product_start")["price"].first()
            .loc[MONTH[0] : MONTH[1]]
        )
        fleet = pd.read_csv(HERE / meta.parent.name.removesuffix("_iex_dam") / "powerplant_units.csv")
        rows.append(
            {
                "fleet": meta.parent.name.removesuffix("_iex_dam"),
                "fleet_MW": round(fleet.max_power.sum()),
                "slots": len(sim),
                "sim_mean": round(sim.mean(), 1),
                "actual_mean": round(actual.mean(), 1),
                "MAE": round((sim - actual).abs().mean(), 1),
                "RMSE": round(((sim - actual) ** 2).mean() ** 0.5, 1),
                "r": round(sim.corr(actual), 3),
                "sim_daily_spread": round(spread(sim), 1),
                "actual_daily_spread": round(spread(actual), 1),
            }
        )
    df = pd.DataFrame(rows).set_index("fleet").sort_values("MAE")
    df.to_csv(HERE / "fleet_scores.csv")
    return df


if __name__ == "__main__":
    if sys.argv[1:] == ["--score"]:
        print(score().to_string())
    else:
        run(sys.argv[1])
