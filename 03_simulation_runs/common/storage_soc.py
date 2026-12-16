"""State-of-charge helpers for storage agents in the day-ahead market.

Day-ahead bids are made at 22:00, before the current day's dispatch is executed, and ASSUME still holds
the INITIAL SOC for every slot of the next day. An agent that reads unit.outputs["soc"] directly
believes the plant is half full every day and sells energy it does not have.
Every agent should therefore call prepare_day() first and use the SOC it returns.
"""

from datetime import timedelta

MIN_BID_MW = 0.1  # IEX minimum bid volume


def projected_soc(unit, until) -> float:
    """SOC at `until`, from the initial SOC through all dispatch already accepted (same limits as
    Storage.execute_current_dispatch; same calculation as Heuristic_simulation/soc_safe_storage.py)."""
    index = unit.index
    dt = index.freq / timedelta(hours=1)
    energy = unit.outputs["energy"]
    soc = unit.initial_soc
    for t in index[index[0] : until]:
        if t >= until:
            break
        p = energy.at[t]
        if p > 0:
            p = min(p, unit.max_power_discharge, unit.calculate_soc_max_discharge(soc))
            soc -= p * dt / unit.efficiency_discharge / unit.capacity
        elif p < 0:
            p = max(p, unit.max_power_charge, unit.calculate_soc_max_charge(soc))
            soc -= p * dt * unit.efficiency_charge / unit.capacity
    return soc


def prepare_day(unit, product_tuples) -> float:
    """Return the real SOC at the start of the auctioned day and write it into the day's slots, because
    Storage.set_dispatch_plan re-checks accepted volumes from the SOC stored at the first accepted slot."""
    start, end = product_tuples[0][0], product_tuples[-1][1]
    soc = min(max(projected_soc(unit, start), unit.min_soc), unit.max_soc)  # removes rounding noise only
    for t in unit.index[start:end]:
        unit.outputs["soc"].at[t] = soc
    return soc
