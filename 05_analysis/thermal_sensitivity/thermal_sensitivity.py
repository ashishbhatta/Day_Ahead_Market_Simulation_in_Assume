"""Sensitivity of the simulated June MCP to the availability of coal and lignite generators.

Paper (Section 4, validation): "the capacity of thermal generators (coal and lignite) bidding at
mid-range prices was scaled by availability factors of 0.8 and 1.2 for June."

How it is done
--------------
1. Base case = June market without storage (folder iex2026_jun_nostorage).
2. For each availability factor f, the base folder is copied and, in powerplant_units.csv,
       max_power_new = f * max_power      for every unit with technology "hard coal" or "lignite"
   All other units (hydro, gas, nuclear, wind, solar, biomass), the demand curves, fuel prices and
   the bidding strategy (powerplant_energy_naive = bid at marginal cost) are unchanged.
   The coal/lignite units are not in availability_df.csv (availability 1 in every slot), so scaling
   max_power is the same as giving them a constant availability of f. Scaling max_power is used
   because it also works for f > 1.
3. Each case is cleared in ASSUME (one case per process to keep memory low).
4. The simulated MCP of 1-30 June is compared with the actual IEX MCP (same 2,880 blocks):
       MAE = mean(|MCP_sim - MCP_actual|),   change = (MAE_f - MAE_base) / MAE_base

Inputs are read from  03_simulation_runs/Heuristic_simulation  (base case folder and actual IEX MCP);
the scenario folders, ASSUME outputs and results are written next to this script in
05_analysis/thermal_sensitivity/.

Usage (ASSUME environment, from 05_analysis):
    python thermal_sensitivity.py            # build, run all cases, score
    python thermal_sensitivity.py --build    # only create the input folders
    python thermal_sensitivity.py --run 0.8  # run one case
    python thermal_sensitivity.py --score    # only score finished runs

Output: thermal_sensitivity/thermal_availability_results.csv
"""

import logging
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent                              # .../05_analysis
SIM = next(p for p in HERE.parents if (p / "03_simulation_runs").is_dir()) / "03_simulation_runs" / "Heuristic_simulation"         # validated simulation folder
BASE_CASE = "iex2026_jun_nostorage"
ACTUAL_MCP = SIM / "iex2026_jun_psh" / "forecasts_df_actual_mcp.csv"
WORK = HERE / "thermal_sensitivity"    # input folders + ASSUME outputs of this test
STUDY_CASE = "iex_dam"
MONTH = ("2026-06-01 00:00", "2026-06-30 23:45")

THERMAL_TECH = {"hard coal", "lignite"}  # thermal units bidding at mid-range prices
FACTORS = [0.8, 1.0, 1.2]                # 1.0 = base case (re-run in the same way)

logging.basicConfig(level=logging.ERROR)


def case_name(factor: float) -> str:
    return f"jun_thermal_{round(factor * 100):03d}"   # 0.8 -> jun_thermal_080


# --------------------------------------------------------------------------- 1. build inputs
def build_case(factor: float) -> Path:
    src, dst = SIM / BASE_CASE, WORK / case_name(factor)
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)

    units = pd.read_csv(dst / "powerplant_units.csv")
    thermal = units["technology"].isin(THERMAL_TECH)
    before = units.loc[thermal, "max_power"].sum()
    units.loc[thermal, "max_power"] *= factor
    units.to_csv(dst / "powerplant_units.csv", index=False)

    print(
        f"{dst.name}: {thermal.sum()} coal/lignite units, "
        f"{before:,.0f} MW -> {units.loc[thermal, 'max_power'].sum():,.0f} MW "
        f"(fleet total {units['max_power'].sum():,.0f} MW)"
    )
    return dst


# --------------------------------------------------------------------------- 2. run ASSUME
def run_case(factor: float) -> None:
    from assume import World
    from assume.scenario.loader_csv import load_scenario_folder

    world = World(database_uri=None, export_csv_path=str(WORK / "outputs"))
    load_scenario_folder(world, inputs_path=str(WORK), scenario=case_name(factor), study_case=STUDY_CASE)
    world.run()


# --------------------------------------------------------------------------- 3. score
def simulated_mcp(factor: float) -> pd.Series:
    meta = WORK / "outputs" / f"{case_name(factor)}_{STUDY_CASE}" / "market_meta.csv"
    mcp = pd.read_csv(meta, parse_dates=["product_start"]).groupby("product_start")["price"].first()
    return mcp.loc[MONTH[0] : MONTH[1]]


def score() -> pd.DataFrame:
    actual = pd.read_csv(ACTUAL_MCP, index_col=0, parse_dates=True)["price_EOM"].loc[MONTH[0] : MONTH[1]]
    rows = []
    for f in FACTORS:
        sim = simulated_mcp(f)
        sim, act = sim.align(actual, join="inner")
        err = sim - act
        rows.append(
            {
                "availability_factor": f,
                "blocks": len(sim),
                "sim_mean": sim.mean(),
                "actual_mean": act.mean(),
                "MAE": err.abs().mean(),
                "RMSE": (err**2).mean() ** 0.5,
                "r": sim.corr(act),
            }
        )
    df = pd.DataFrame(rows).set_index("availability_factor")
    base_mae = df.loc[1.0, "MAE"]
    df["MAE_change_%"] = (df["MAE"] - base_mae) / base_mae * 100
    df = df.round({"sim_mean": 1, "actual_mean": 1, "MAE": 1, "RMSE": 1, "r": 3, "MAE_change_%": 1})
    df.to_csv(WORK / "thermal_availability_results.csv")
    return df


# --------------------------------------------------------------------------- main
if __name__ == "__main__":
    args = sys.argv[1:]
    WORK.mkdir(exist_ok=True)
    if args[:1] == ["--build"]:
        for f in FACTORS:
            build_case(f)
    elif args[:1] == ["--run"]:
        run_case(float(args[1]))
    elif args[:1] == ["--score"]:
        print(score().to_string())
    else:
        for f in FACTORS:
            build_case(f)
        for f in FACTORS:  # one ASSUME run per process (memory)
            print(f"=== running {case_name(f)}", flush=True)
            subprocess.run([sys.executable, __file__, "--run", str(f)], check=True)
        print(score().to_string())
