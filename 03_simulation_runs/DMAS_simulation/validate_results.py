"""Check the DMAS runs and write the results tables to 04_simulation_outputs/dmas/.

    python validate_results.py      (after run_simulations.py)
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "common"))

from iex_validate import main  # noqa: E402

if __name__ == "__main__":
    main("dmas", HERE)
