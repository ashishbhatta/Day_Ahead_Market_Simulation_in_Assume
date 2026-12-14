"""Monte Carlo: +/-5 % forecast error, N replications per case, on the validated replica.

Usage: python run_mc.py <case> [<case> ...] [--n 10000] [--pct 0.05]
Results: results/<case>.csv (one row per replication; resumes if stopped).
Replication i uses seed 1_000_000 + i, so Jan and Jun results can be paired by index.
"""

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fast_storage_market as fsm  # noqa: E402

SEED0 = 1_000_000
FLUSH = 250


def run_case(case: str, n: int, pct: float) -> None:
    out = HERE / "results" / f"{case}.csv"
    out.parent.mkdir(exist_ok=True)
    done = pd.read_csv(out) if out.exists() else pd.DataFrame()
    start = len(done)
    if start >= n:
        print(f"{case}: already {start} runs", flush=True)
        return
    c = fsm.load_case(HERE.parent / case)
    rows, t0 = [], time.time()
    for i in range(start, n):
        rng = np.random.default_rng(SEED0 + i)
        r = fsm.simulate(c, fsm.perturb(c.forecast, rng, pct), seed=SEED0 + i)
        rows.append({"run": i, "seed": SEED0 + i, **r})
        if len(rows) == FLUSH or i == n - 1:
            pd.DataFrame(rows).to_csv(out, mode="a", header=not out.exists(), index=False)
            rows = []
            rate = (i + 1 - start) / (time.time() - t0)
            print(f"{case}: {i + 1}/{n}  ({rate:.1f} runs/s)", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cases", nargs="+")
    ap.add_argument("--n", type=int, default=10_000)
    ap.add_argument("--pct", type=float, default=0.05)
    a = ap.parse_args()
    for case in a.cases:
        run_case(case, a.n, a.pct)
