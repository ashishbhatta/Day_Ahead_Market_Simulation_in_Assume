"""Run the four IEX DAM storage cases with the SOC-safe strategy.

Order (with the ASSUME python environment):
    python run_simulations.py iex2026_jan_nostorage iex2026_jun_nostorage
    python make_forecasts.py        # simulated no-storage MCP -> forecasts_df.csv of storage cases
    python run_simulations.py iex2026_jan_psh       # then each storage case (one per call
    python run_simulations.py iex2026_jan_bess      #  keeps memory use low)
    python run_simulations.py iex2026_jun_psh
    python run_simulations.py iex2026_jun_bess
    python validate_results.py

Results are written to  04_simulation_outputs/<case>_iex_dam/  (project folder)  (unit_dispatch.csv, market_meta.csv,
market_orders.csv, ...). Afterwards run  validate_results.py.

CSV files are always written. Option --db: auto (default: also Grafana's database if it is running),
csv, local_db (SQLite file) or timescale (Grafana). See ../common/iex_runner.py.
"""

import argparse
import logging
import sys
from pathlib import Path

from assume import World
from assume.scenario.loader_csv import load_scenario_folder

from soc_safe_storage import StorageEnergyHeuristicSafeStrategy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "common"))
from iex_runner import database_uri  # noqa: E402

# project folder = first parent containing 04_simulation_outputs (works wherever the project is placed)
ROOT = next(p for p in HERE.parents if (p / "04_simulation_outputs").is_dir())
OUT = ROOT / "04_simulation_outputs"   # ASSUME results (<case>_iex_dam) and summaries
NOSTORAGE = ["iex2026_jan_nostorage", "iex2026_jun_nostorage"]
STORAGE = ["iex2026_jan_psh", "iex2026_jan_bess", "iex2026_jun_psh", "iex2026_jun_bess"]
CASES = NOSTORAGE + STORAGE
STUDY_CASE = "iex_dam"

logging.basicConfig(level=logging.WARNING)


def keep_extra_files(folder: Path) -> dict:
    """ASSUME empties <case>_iex_dam before writing its CSVs. Keep the other files of that
    folder (market_order_analysis.py, summary.txt) so they can be put back after the run."""
    if not folder.is_dir():
        return {}
    return {p.name: p.read_bytes() for p in folder.iterdir() if p.is_file() and p.suffix != ".csv"}


def restore_extra_files(folder: Path, kept: dict) -> None:
    if not kept:
        return
    folder.mkdir(parents=True, exist_ok=True)
    for name, data in kept.items():
        (folder / name).write_bytes(data)


def run(case: str, uri: str | None = None) -> None:
    print(f"=== running {case}", flush=True)
    case_dir = OUT / f"{case}_{STUDY_CASE}"
    kept = keep_extra_files(case_dir)
    world = World(database_uri=uri, export_csv_path=str(OUT))
    world.bidding_strategies["storage_energy_heuristic_safe"] = StorageEnergyHeuristicSafeStrategy
    load_scenario_folder(world, inputs_path=str(HERE), scenario=case, study_case=STUDY_CASE)
    world.run()
    restore_extra_files(case_dir, kept)
    print(f"=== finished {case}", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Run the IEX cases of the paper (heuristic storage strategy).")
    ap.add_argument("cases", nargs="*", help=f"cases to run (default: all): {', '.join(CASES)}")
    ap.add_argument("--db", choices=["auto", "csv", "local_db", "timescale"], default="auto",
                    help="where results are stored besides the CSV files (default: auto)")
    args = ap.parse_args()
    cases = args.cases or CASES
    unknown = set(cases) - set(CASES)
    if unknown:
        sys.exit(f"unknown case(s): {sorted(unknown)}; choose from {CASES}")
    uri = database_uri(args.db)
    for case in cases:
        run(case, uri)
