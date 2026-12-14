"""Spot check: one perturbed forecast per case, run in full ASSUME and in the replica.

Usage: python spot_check_assume.py <case> <seed>
"""

import logging
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
N = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(N))
import fast_storage_market as fsm  # noqa: E402

logging.basicConfig(level=logging.ERROR)


def main(case: str, seed: int):
    src = N / case
    spot = HERE / "spot"
    name = f"{case}_seed{seed}"
    dst = spot / name
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("*_actual_mcp.csv"))

    c = fsm.load_case(src)
    noisy = fsm.perturb(c.forecast, np.random.default_rng(seed))
    pd.DataFrame({"price_EOM": noisy}, index=pd.Index(c.fc_index, name="datetime")).to_csv(
        dst / "forecasts_df.csv", date_format="%Y-%m-%d %H:%M:%S"
    )
    rep = fsm.simulate(c, noisy)

    from assume import World
    from assume.scenario.loader_csv import load_scenario_folder
    from soc_safe_storage import StorageEnergyHeuristicSafeStrategy

    world = World(database_uri=None, export_csv_path=str(spot / "outputs"))
    world.bidding_strategies["storage_energy_heuristic_safe"] = StorageEnergyHeuristicSafeStrategy
    load_scenario_folder(world, inputs_path=str(spot), scenario=name, study_case="iex_dam")
    world.run()

    res = spot / "outputs" / f"{name}_iex_dam"
    meta = pd.read_csv(res / "market_meta.csv", parse_dates=["product_start"])
    price = meta.groupby("product_start")["price"].first().reindex(c.slots).values
    st = pd.read_csv(dst / "storage_units.csv").iloc[0]["name"]
    ud = pd.read_csv(res / "unit_dispatch.csv", parse_dates=["time"])
    ud = ud[ud.unit == st].set_index("time").sort_index()
    power = ud["power"].reindex(c.slots).fillna(0).values
    soc_end = float(ud["soc"].get(c.slots[-1] + pd.Timedelta("15min")))
    asm = fsm.summarize(c, price, power, soc_end)
    keys = ["E_charged_MWh", "E_discharged_MWh", "net_M_NPR", "net_adjusted_M_NPR", "SOC_end_pct"]
    print(f"{name}: " + "  ".join(f"{k} replica {rep[k]:.2f} / ASSUME {asm[k]:.2f}" for k in keys), flush=True)
    shutil.rmtree(dst)
    shutil.rmtree(res)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
