"""Shared runner for the storage bidding agents (DMAS now, RL or others later).

An agent folder (e.g. DMAS_simulation) only holds its strategy, its case folders and a short
run_simulations.py that calls main(). See README.md in this folder for adding a new agent.

Results: 04_simulation_outputs/<agent>/<case>_<agent>/   (CSV files, always written)

Optional database (--db):
    auto       TimescaleDB if it is running (start_grafana), otherwise CSV only   (default)
    csv        CSV files only
    local_db   CSV files + one SQLite file  04_simulation_outputs/local_db/assume_db.db
    timescale  CSV files + TimescaleDB, shown in Grafana (stops if it is not running)

The database address can be changed with the environment variable IEX_DB_URI, the ports with
IEX_DB_PORT and IEX_GRAFANA_PORT.
"""

import argparse
import logging
import os
import sys
from pathlib import Path

from sqlalchemy import create_engine, text

RUNS = Path(__file__).resolve().parents[1]  # 03_simulation_runs
OUT = RUNS.parent / "04_simulation_outputs"
LOCAL_DB_FILE = OUT / "local_db" / "assume_db.db"

# assume/assume is the public default login of the ASSUME database; it is only reachable from this computer
TIMESCALE_URI = os.environ.get("IEX_DB_URI") or (
    f"postgresql+psycopg://assume:assume@localhost:{os.environ.get('IEX_DB_PORT') or 5432}/assume"
)
GRAFANA_URL = f"http://localhost:{os.environ.get('IEX_GRAFANA_PORT') or 3000}"
DASHBOARD = GRAFANA_URL + "/d/aemnxld4ukgsga"  # "ASSUME: Main overview"


def find_cases(folder: Path) -> list[str]:
    """Case folders = subfolders with a config.yaml."""
    return sorted(p.parent.name for p in folder.glob("*/config.yaml"))


def timescale_running() -> bool:
    try:
        engine = create_engine(TIMESCALE_URI, connect_args={"connect_timeout": 3})
        with engine.connect() as con:
            con.execute(text("select 1"))
        engine.dispose()
        return True
    except Exception:
        return False


def database_uri(db: str) -> str | None:
    """Database address for ASSUME (None = CSV files only)."""
    if db == "csv":
        return None
    if db == "local_db":
        LOCAL_DB_FILE.parent.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{LOCAL_DB_FILE.as_posix()}"
    if timescale_running():
        return TIMESCALE_URI
    if db == "timescale":
        sys.exit("The database is not running. Start it with start_grafana (project folder) and try again,\n"
                 "or use --db csv / --db local_db.")
    return None  # auto


def run(agent: str, folder: Path, case: str, strategies: dict, uri: str | None) -> None:
    # imported here so that --help and the database check stay fast
    from assume import World
    from assume.scenario.loader_csv import load_scenario_folder, run_learning

    target = "CSV files" if uri is None else "CSV files + " + ("local_db" if uri.startswith("sqlite") else "Grafana database")
    print(f"=== running {case} with agent '{agent}'  ({target})", flush=True)
    world = World(database_uri=uri, export_csv_path=str(OUT / agent))
    world.bidding_strategies.update(strategies)
    # the study case in config.yaml has the agent's name, so every run has its own name: <case>_<agent>
    load_scenario_folder(world, inputs_path=str(folder), scenario=case, study_case=agent)
    if world.learning_mode:  # learning agents: train first, then run once with the trained policy
        run_learning(world)
    world.run()
    print(f"=== finished {case}: {OUT / agent / f'{case}_{agent}'}", flush=True)
    if uri == TIMESCALE_URI:
        print(f"    Grafana: {DASHBOARD}?var-simulation={case}_{agent}  (then click 'Set time filter to full simulation horizon')")


def main(agent: str, folder: Path, strategies: dict) -> None:
    """Command line of an agent's run_simulations.py."""
    logging.basicConfig(level=logging.WARNING)
    # bids above the price cap are set to the cap; thousands of these harmless messages hide real problems
    logging.getLogger("assume.markets.base_market").addFilter(
        lambda record: "exceeds maximum price" not in record.getMessage()
    )
    cases = find_cases(folder)
    ap = argparse.ArgumentParser(description=f"Run IEX storage cases with the {agent} agent.")
    ap.add_argument("cases", nargs="*", help=f"cases to run (default: all): {', '.join(cases)}")
    ap.add_argument("--db", choices=["auto", "csv", "local_db", "timescale"], default="auto",
                    help="where results are stored besides the CSV files (default: auto)")
    args = ap.parse_args()
    unknown = set(args.cases) - set(cases)
    if unknown:
        sys.exit(f"unknown case(s): {sorted(unknown)}; choose from {cases}")
    uri = database_uri(args.db)
    for case in args.cases or cases:
        run(agent, folder, case, strategies, uri)
