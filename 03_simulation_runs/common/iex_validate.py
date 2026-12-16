"""Validation and results tables of a storage bidding agent.

Uses the checks and revenue formulas of Heuristic_simulation/validate_results.py (the paper), so all
agents are measured in the same way. Writes to 04_simulation_outputs/<agent>/:
    results_summary.csv / .md   monthly results and checks
    annual_summary.csv          annual earning and gap to the ARR
and 04_simulation_outputs/agent_comparison.csv: annual results of the paper's heuristic and all agents.
"""

import sys
from pathlib import Path

import pandas as pd

from iex_runner import OUT, RUNS

sys.path.insert(0, str(RUNS / "Heuristic_simulation"))
import validate_results as paper  # noqa: E402

PLANTS = ("psh", "bess")


def compare_agents() -> pd.DataFrame:
    """Annual results of the heuristic (top level of 04_simulation_outputs) and of every agent subfolder."""
    rows = []
    for f in [OUT / "annual_summary.csv", *sorted(OUT.glob("*/annual_summary.csv"))]:
        if f.exists():
            a = pd.read_csv(f)
            a.insert(0, "agent", "heuristic (paper)" if f.parent == OUT else f.parent.name)
            rows.append(a[["agent", "plant", "annual_earning_M_NPR", "ARR_M_NPR", "revenue_gap_M_NPR"]])
    table = pd.concat(rows, ignore_index=True)
    table.to_csv(OUT / "agent_comparison.csv", index=False)
    return table


def main(agent: str, folder: Path) -> None:
    paper.HERE, paper.OUT, paper.STUDY_CASE = folder, OUT / agent, agent
    rows = []
    for month in paper.MONTHS:
        for plant in PLANTS:
            try:
                rows.append(paper.analyse(month, plant))
            except FileNotFoundError:
                print(f"not run yet, skipped: iex2026_{month}_{plant}")
    if not rows:
        sys.exit("No results found. Run run_simulations.py first.")
    df = pd.DataFrame(rows).set_index("case")
    df.T.to_csv(OUT / agent / "results_summary.csv")
    lines = [f"# Results summary, agent '{agent}' (executed dispatch, calendar month)", "", df.T.to_string(), ""]

    annual = []
    for plant in PLANTS:
        net = df[df.plant == plant].set_index("month")["net_revenue_adjusted_M_NPR"]
        if set(paper.MONTHS) <= set(net.index):
            earning = paper.N_OP * net.sum()
            arr = paper.ARR_M_NPR[plant]
            annual.append({"plant": plant.upper(), "annual_earning_M_NPR": round(earning, 1),
                           "ARR_M_NPR": arr, "revenue_gap_M_NPR": round(arr - earning, 1)})
    if annual:
        a = pd.DataFrame(annual).set_index("plant")
        a.to_csv(OUT / agent / "annual_summary.csv")
        lines += [f"# Annual ({paper.OPERATING_DAYS} operating days, adjusted net revenue)", "", a.T.to_string(), "",
                  "# Comparison of the agents", "", compare_agents().to_string(index=False), ""]
    (OUT / agent / "results_summary.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    if not df["ALL_CHECKS_PASS"].all():
        sys.exit("WARNING: at least one check failed (see the check_ rows above).")
