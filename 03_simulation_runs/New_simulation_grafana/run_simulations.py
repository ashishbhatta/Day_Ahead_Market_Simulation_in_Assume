"""Run the IEX DAM cases with the SOC-safe strategy.

Order (with the ASSUME python environment):
    python run_simulations.py iex2026_jan_nostorage iex2026_jun_nostorage
    python make_forecasts.py        # simulated no-storage MCP -> forecasts_df.csv of storage cases
    python run_simulations.py iex2026_jan_psh       # then each storage case (one per call
    python run_simulations.py iex2026_jan_bess      #  keeps memory use low)
    python run_simulations.py iex2026_jun_psh
    python run_simulations.py iex2026_jun_bess
    python validate_results.py

Where results are stored (choose with DATA_FORMAT below, or --db on the command line):
    "csv"        only CSV files in outputs/<case>_iex_dam/                          (default)
    "local_db"   CSV files + a local SQLite database file  outputs/local_db/assume_db.db
    "timescale"  CSV files + the TimescaleDB database of the ASSUME docker setup,
                 viewable in Grafana at http://localhost:3000 (user/password: assume/assume).
                 Docker Desktop must be running and the containers started first:
                     cd <folder of your ASSUME git clone, which holds docker-compose.yml>
                     docker compose up -d
The CSV files are always written, because validate_results.py and make_forecasts.py read them.

Examples:
    python run_simulations.py iex2026_jan_psh                    (uses DATA_FORMAT)
    python run_simulations.py iex2026_jan_psh --db local_db
    python run_simulations.py iex2026_jan_psh --db timescale
"""

import argparse
import logging
import socket
import sys
from pathlib import Path

from assume import World
from assume.scenario.loader_csv import load_scenario_folder

from soc_safe_storage import StorageEnergyHeuristicSafeStrategy

HERE = Path(__file__).resolve().parent
NOSTORAGE = ["iex2026_jan_nostorage", "iex2026_jun_nostorage"]
STORAGE = ["iex2026_jan_psh", "iex2026_jan_bess", "iex2026_jun_psh", "iex2026_jun_bess"]
CASES = NOSTORAGE + STORAGE
STUDY_CASE = "iex_dam"

# ---- choose where results are stored: "csv", "local_db" or "timescale" ----
DATA_FORMAT = "csv"

LOCAL_DB_FILE = HERE / "outputs" / "local_db" / "assume_db.db"
# psycopg (version 3) is the PostgreSQL driver installed in the assume_dmas environment
TIMESCALE_URI = "postgresql+psycopg://assume:assume@localhost:5432/assume"

logging.basicConfig(level=logging.WARNING)


def database_uri(data_format: str):
    """Return the database address for ASSUME (None = no database, CSV only)."""
    if data_format == "csv":
        return None
    if data_format == "local_db":
        LOCAL_DB_FILE.parent.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{LOCAL_DB_FILE.as_posix()}"
    if data_format == "timescale":
        try:
            socket.create_connection(("localhost", 5432), timeout=3).close()
        except OSError:
            sys.exit(
                "TimescaleDB is not reachable on localhost:5432.\n"
                "Start Docker Desktop, then run:\n"
                "    cd <folder of your ASSUME git clone, which holds docker-compose.yml>\n"
                "    docker compose up -d\n"
                "and try again (or use --db csv / --db local_db)."
            )
        return TIMESCALE_URI
    sys.exit(f"unknown data format {data_format!r}; choose csv, local_db or timescale")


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


def run(case: str, data_format: str) -> None:
    print(f"=== running {case}  (results: {data_format})", flush=True)
    case_dir = HERE / "outputs" / f"{case}_{STUDY_CASE}"
    kept = keep_extra_files(case_dir)
    world = World(database_uri=database_uri(data_format), export_csv_path=str(HERE / "outputs"))
    world.bidding_strategies["storage_energy_heuristic_safe"] = StorageEnergyHeuristicSafeStrategy
    load_scenario_folder(world, inputs_path=str(HERE), scenario=case, study_case=STUDY_CASE)
    world.run()
    restore_extra_files(case_dir, kept)
    print(f"=== finished {case}", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Run IEX DAM simulation cases.")
    ap.add_argument("cases", nargs="*", help=f"case folders (default: all) – {CASES}")
    ap.add_argument("--db", choices=["csv", "local_db", "timescale"], default=DATA_FORMAT,
                    help=f"where to store results (default: {DATA_FORMAT})")
    args = ap.parse_args()
    cases = args.cases or CASES
    unknown = set(cases) - set(CASES)
    if unknown:
        sys.exit(f"unknown case(s): {sorted(unknown)}; choose from {CASES}")
    for case in cases:
        run(case, args.db)
