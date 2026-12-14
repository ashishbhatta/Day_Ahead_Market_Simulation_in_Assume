"""Annual earning and annual discharged energy of the PSH and BESS (paper Eq. net_annual_revenue).

Only January and June 2026 are simulated (31 + 30 = 61 days). Both months are scaled to a year of
345 operating days (365 days less 20 days of outage, as in the LCOS / ARR assessment):

    N_op = 345 / 61 = 5.656

    Annual earning    = N_op * (adjusted net revenue Jan + adjusted net revenue Jun)     (M NPR/yr)
    Annual discharge  = N_op * (discharged energy Jan  + discharged energy Jun)          (GWh/yr)
    Revenue gap       = ARR - annual earning
    ARR recovered     = annual earning / ARR

The monthly values come from monthly_storage_metrics.monthly_values() (same folder), which reads the
simulation results in place (04_simulation_outputs); nothing is copied here.
Unrounded monthly values are used, so the annual numbers are not affected by rounding of the table.

ARR (annual revenue requirement) = N_days * H * P * LCOS, with N_days = 345 and P = 100 MW,
rounded to whole M NPR as in the paper:
    PSH  : H = 6 h, LCOS 10.25  NPR/kWh -> 2,121.75 -> 2,122 M NPR/yr
    BESS : H = 4 h, LCOS 13.875 NPR/kWh -> 1,914.75 -> 1,915 M NPR/yr

Usage:  python annual_storage_metrics.py
Output: annual_storage_metrics.csv (in this folder) and the table printed on screen.
"""

from pathlib import Path

import pandas as pd

from monthly_storage_metrics import PLANTS, monthly_values

HERE = Path(__file__).resolve().parent
OPERATING_DAYS = 345
SIMULATED_DAYS = 31 + 30            # January + June
N_OP = OPERATING_DAYS / SIMULATED_DAYS
ARR_M_NPR = {"PSH": 2122.0, "BESS": 1915.0}


def annual_metrics(plant: str) -> dict:
    jan, jun = monthly_values("Jan", plant), monthly_values("Jun", plant)
    adj = lambda v: v["net"] + v["d_r"]                       # adjusted net revenue (NPR)

    earning = N_OP * (adj(jan) + adj(jun)) / 1e6              # M NPR / yr
    discharge = N_OP * (jan["e_dis"] + jun["e_dis"]) / 1e3    # GWh / yr
    arr = ARR_M_NPR[plant]
    return {
        "Adjusted net revenue Jan (M NPR)": round(adj(jan) / 1e6, 2),
        "Adjusted net revenue Jun (M NPR)": round(adj(jun) / 1e6, 2),
        "Discharged energy Jan (MWh)": round(jan["e_dis"], 1),
        "Discharged energy Jun (MWh)": round(jun["e_dis"], 1),
        "Scaling factor N_op (345/61)": round(N_OP, 3),
        "Annual earning (M NPR/yr)": round(earning, 1),
        "Annual discharge (GWh/yr)": round(discharge, 1),
        "ARR (M NPR/yr)": arr,
        "Revenue gap (M NPR/yr)": round(arr - earning, 1),
        "ARR recovered (%)": round(earning / arr * 100, 1),
    }


def main() -> None:
    table = pd.DataFrame({plant: annual_metrics(plant) for plant in PLANTS})
    table.index.name = "Quantity"
    table.to_csv(HERE / "annual_storage_metrics.csv")
    print(table.to_string())


if __name__ == "__main__":
    main()
