"""SOC-safe DMAS storage agent for the IEX DAM (96 x 15 min, pay-as-clear).

DMAS idea: every day the plant solves a linear program that maximises its arbitrage profit on
the price forecast, and offers the optimal schedule, one price-quantity order per 15-min block
(order prices and parameters: assume/strategies/dmas_storage_simple.py).

Added here, so that every accepted order can be delivered (same three fixes as Heuristic_simulation/soc_safe_storage.py):
1. The LP starts from the SOC projected from all dispatch already accepted, not from the stale
   initial SOC that ASSUME still holds for the next day when bids are made (22:00).
2. The LP tracks two energy levels through the day:
     e_low  - counts only the discharge orders (no charge order accepted), kept >= min_soc
     e_high - counts only the charge orders (no discharge order accepted), kept <= max_soc
   The real SOC lies between them whichever orders the market accepts. Energy bought today
   can therefore be sold from tomorrow on, not later the same day.
3. The projected SOC is written into the next day's slots, because Storage.set_dispatch_plan
   re-checks accepted volumes from the SOC stored at the day's first accepted slot.

Register before loading a scenario:
    world.bidding_strategies["storage_dmas_safe"] = StorageDmasSafeStrategy
Options (config.yaml, bidding_strategy_params): final_soc (planned SOC at the end of each day,
0..1; default = the day's starting SOC), bid_mode: simple.
"""

import numpy as np
import pandas as pd
import pyomo.environ as pyo
from assume.strategies.dmas_storage_simple import StorageEnergyOptimizationDmasSimpleStrategy
from pyomo.opt import TerminationCondition

from storage_soc import MIN_BID_MW, prepare_day  # ../common


class StorageDmasSafeStrategy(StorageEnergyOptimizationDmasSimpleStrategy):
    def calculate_bids(self, unit, market_config, product_tuples, **kwargs):
        prepare_day(unit, product_tuples)  # real SOC at the start of the day
        return super().calculate_bids(unit, market_config, product_tuples, **kwargs)

    def optimize_schedule(self, unit, prices, dt_hours, soc_start):
        n, cap = len(prices), unit.capacity
        eta_c, eta_d = unit.efficiency_charge, unit.efficiency_discharge
        e_min, e_max, e0 = unit.min_soc * cap, unit.max_soc * cap, soc_start * cap
        p_ch = abs(unit.max_power_charge)
        target = soc_start if self.final_soc is None else self.final_soc
        e_end = min(max(target * cap, e_min), e_max, e0 + n * dt_hours * p_ch * eta_c)

        m = pyo.ConcreteModel("dmas_storage_safe")
        m.T = pyo.RangeSet(0, n - 1)
        m.charge = pyo.Var(m.T, bounds=(0, p_ch))  # MW from the grid
        m.discharge = pyo.Var(m.T, bounds=(0, unit.max_power_discharge))  # MW to the grid
        m.e_low = pyo.Var(m.T, bounds=(e_min, None))  # MWh, discharge orders only
        m.e_high = pyo.Var(m.T, bounds=(None, e_max))  # MWh, charge orders only

        m.low = pyo.Constraint(m.T, rule=lambda m, t: m.e_low[t]
                               == (e0 if t == 0 else m.e_low[t - 1]) - dt_hours * m.discharge[t] / eta_d)
        m.high = pyo.Constraint(m.T, rule=lambda m, t: m.e_high[t]
                                == (e0 if t == 0 else m.e_high[t - 1]) + dt_hours * m.charge[t] * eta_c)
        # planned energy (all orders accepted) = e_low + e_high - e0
        m.end_soc = pyo.Constraint(expr=m.e_low[n - 1] + m.e_high[n - 1] - e0 >= e_end - 1e-6)
        m.obj = pyo.Objective(
            expr=dt_hours * sum(
                (prices[t] - unit.additional_cost_discharge) * m.discharge[t]
                - (prices[t] + unit.additional_cost_charge) * m.charge[t]
                for t in m.T
            ),
            sense=pyo.maximize,
        )
        result = self.opt.solve(m)
        if result.solver.termination_condition != TerminationCondition.optimal:
            raise RuntimeError(f"{unit.id}: DMAS schedule not optimal ({result.solver.termination_condition})")

        charge = np.array([pyo.value(m.charge[t]) for t in m.T])
        discharge = np.array([pyo.value(m.discharge[t]) for t in m.T])
        charge[charge < MIN_BID_MW] = 0  # IEX minimum bid volume
        discharge[discharge < MIN_BID_MW] = 0
        soc = soc_start + np.cumsum(charge * eta_c - discharge / eta_d) * dt_hours / cap
        return pd.DataFrame(
            {"charge": charge, "discharge": discharge, "power": discharge - charge, "soc": soc, "price": prices}
        )
