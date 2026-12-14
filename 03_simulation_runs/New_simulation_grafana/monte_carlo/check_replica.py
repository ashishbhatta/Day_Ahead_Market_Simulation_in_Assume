"""Compare the fast replica (no noise) with the ASSUME results for the four storage cases."""
import sys, time
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
import fast_storage_market as fsm
HERE = Path(__file__).parent; N = HERE.parent
ref = pd.read_csv(N / "outputs" / "results_summary.csv", index_col=0)
rows = []
for case in ["iex2026_jan_psh", "iex2026_jan_bess", "iex2026_jun_psh", "iex2026_jun_bess"]:
    c = fsm.load_case(N / case); t = time.time(); r = fsm.simulate(c); dt = time.time() - t
    a = ref[case]
    rows.append({"case": case, "sec/run": round(dt, 2),
                 "E_dis replica": round(r["E_discharged_MWh"], 1), "E_dis ASSUME": float(a["E_discharged_MWh"]),
                 "E_ch replica": round(r["E_charged_MWh"], 1), "E_ch ASSUME": float(a["E_charged_MWh"]),
                 "net replica": round(r["net_M_NPR"], 2), "net ASSUME": float(a["net_revenue_M_NPR"]),
                 "adj replica": round(r["net_adjusted_M_NPR"], 2), "adj ASSUME": float(a["net_revenue_adjusted_M_NPR"]),
                 "SOC_end replica": round(r["SOC_end_pct"], 2), "SOC_end ASSUME": float(a["SOC_end_pct"])})
df = pd.DataFrame(rows).set_index("case").T
print(df.to_string()); df.to_csv(HERE / "replica_check.csv")
