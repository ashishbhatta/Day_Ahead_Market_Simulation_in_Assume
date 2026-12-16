"""Run the IEX storage cases with the SOC-safe DMAS agent (see README.md).

    python run_simulations.py                                  all four cases
    python run_simulations.py iex2026_jan_psh                  one case
    python run_simulations.py iex2026_jan_psh --db timescale   also store it for Grafana (--help: all options)

Results: 04_simulation_outputs/dmas/<case>_dmas/
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "common"))

from iex_runner import main  # noqa: E402
from soc_safe_dmas import StorageDmasSafeStrategy  # noqa: E402

if __name__ == "__main__":
    main("dmas", HERE, {"storage_dmas_safe": StorageDmasSafeStrategy})
