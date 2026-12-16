"""Search capacity scale factors per technology (January) that minimise MAE vs actual IEX MCP."""
import sys, time, itertools
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
import fast_clearing as fc

base = Path(__file__).parent / "C_june_7de4c2c5"
p, a, du, d = fc.load(base)
actual = pd.read_csv(base.parent.parent / "iex2026_jan_psh" / "forecasts_df_actual_mcp.csv", index_col=0, parse_dates=True)["price_EOM"].loc[fc.MONTH[0]:fc.MONTH[1]]
groups = {"solar": ["solar"], "wind": ["wind_onshore"], "hydro": ["hydro"], "biomass": ["biomass"],
          "coal": ["hard coal"], "lignite": ["lignite"], "nuclear": ["nuclear"], "gas": ["gas", "combined cycle gas turbine"]}
def run(f):
    scale = {t: f[g] for g, ts in groups.items() for t in ts}
    s = fc.simulate(p, a, du, d, scale)
    return (s - actual).abs().mean(), s.corr(actual), s.mean()
t = time.time(); base_res = run({g: 1.0 for g in groups}); print("base", [round(x, 3) for x in base_res], f"{time.time()-t:.1f}s", flush=True)
f = {g: 1.0 for g in groups}; best = -base_res[1]
steps = [2.0, 1.5, 1.25, 1.1]
for step in steps:
    improved = True
    while improved:
        improved = False
        for g in groups:
            for mult in (step, 1 / step):
                trial = dict(f); trial[g] = min(4.0, max(0.1, f[g] * mult))
                mae, r, m = run(trial)
                if -r < best - 0.002:
                    best, f, improved = -r, trial, True
                    print(f"step {step} {g} -> {trial[g]:.3f}  MAE {mae:.1f} r {r:.3f} mean {m:.0f}", flush=True)
print("FINAL", {g: round(v, 3) for g, v in f.items()}, [round(x, 3) for x in run(f)])
