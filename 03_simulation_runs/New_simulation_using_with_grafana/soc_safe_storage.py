"""SOC-safe version of ASSUME's storage_energy_heuristic_flexable strategy.

Bidding rule (unchanged from the paper):
    For each 15-min block t the plant compares the price forecast p_t with the mean
    forecast price over a window of 12 h before and 12 h after t.
      p_t > mean -> sell (discharge) bid at  mean / eta_discharge
      p_t < mean -> buy  (charge)    bid at  mean * eta_charge
      p_t = mean -> no bid

What is different:
    The original strategy sizes the 96 bids of a day with ONE projected SOC that assumes
    every bid is accepted. When a charge bid is not accepted, later discharge bids are sized
    on energy that was never stored, the market accepts them, and the plant sells energy
    it does not have.

    Here two projected SOCs are tracked through the day:
      soc_low  - counts only discharge bids (as if no charge bid were accepted).
                 Each discharge bid is limited so that soc_low never goes below min_soc.
      soc_high - counts only charge bids (as if no discharge bid were accepted).
                 Each charge bid is limited so that soc_high never goes above max_soc.
    Whatever subset of bids the market accepts, the real SOC stays between soc_low and
    soc_high, so every accepted bid can be delivered: accepted volume = executed dispatch.

    No end-of-month SOC target is imposed (paper option A); revenue is corrected for the
    initial stored energy in post-processing.

Register before loading a scenario:
    world.bidding_strategies["storage_energy_heuristic_safe"] = StorageEnergyHeuristicSafeStrategy
"""

from datetime import timedelta

from assume.common.base import MinMaxChargeStrategy, SupportsMinMaxCharge
from assume.common.market_objects import MarketConfig, Orderbook, Product
from assume.common.utils import parse_duration
from assume.strategies.flexable_storage import calculate_price_average

MIN_BID_MW = 0.1  # IEX minimum bid volume


class StorageEnergyHeuristicSafeStrategy(MinMaxChargeStrategy):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.foresight = parse_duration(kwargs.get("eom_foresight", "12h"))

    def calculate_bids(
        self,
        unit: SupportsMinMaxCharge,
        market_config: MarketConfig,
        product_tuples: list[Product],
        **kwargs,
    ) -> Orderbook:
        first_start = product_tuples[0][0]
        soc_start = self.projected_soc(unit, first_start)
        # At this point ASSUME still holds the initial SOC (stale) for every slot of the next day.
        # When the market result arrives, Storage.set_dispatch_plan recomputes the SOC starting
        # from the day's FIRST ACCEPTED slot and clips accepted volumes against that value.
        # No energy moves before the first accepted slot, so the SOC there equals the day's
        # starting SOC: write the projected value into all slots of the day so both agree.
        # (Execution overwrites these values with the real SOC as the day is delivered.)
        soc_series = unit.outputs["soc"]
        last_end = product_tuples[-1][1]
        for t in unit.index[first_start:last_end]:
            soc_series.at[t] = soc_start
        soc_low = soc_start
        soc_high = soc_start

        cap = unit.capacity
        eta_c = unit.efficiency_charge
        eta_d = unit.efficiency_discharge
        p_dis_max = unit.max_power_discharge  # > 0
        p_ch_max = abs(unit.max_power_charge)  # stored negative in ASSUME

        price_forecast = unit.forecaster.price[market_config.market_id]

        bids = []
        for start, end, *_ in product_tuples:
            dt = (end - start) / timedelta(hours=1)
            average_price = calculate_price_average(
                current_time=start,
                foresight=self.foresight,
                price_forecast=price_forecast,
            )
            p_t = price_forecast[start]

            if p_t > average_price:
                # energy that is certainly available, even if no charge bid clears
                limit = (soc_low - unit.min_soc) * cap * eta_d / dt
                volume = max(0.0, min(p_dis_max, limit))
                if volume < MIN_BID_MW:
                    continue
                soc_low -= volume * dt / eta_d / cap
                price = average_price / eta_d
            elif p_t < average_price:
                # room that is certainly free, even if no discharge bid clears
                limit = (unit.max_soc - soc_high) * cap / eta_c / dt
                volume = max(0.0, min(p_ch_max, limit))
                if volume < MIN_BID_MW:
                    continue
                soc_high += volume * dt * eta_c / cap
                volume = -volume
                price = average_price * eta_c
            else:
                continue

            bids.append(
                {
                    "start_time": start,
                    "end_time": end,
                    "only_hours": None,
                    "price": price,
                    "volume": volume,
                    "node": unit.node,
                }
            )

        return self.remove_empty_bids(bids)

    @staticmethod
    def projected_soc(unit, until) -> float:
        """SOC at `until`, projected from the initial SOC through all dispatch already accepted.

        The day-ahead bids are made (22:00) before the current day's dispatch is executed, and
        ASSUME pre-fills future SOC values with the initial SOC, so unit.outputs["soc"] at the
        next day's start is not yet the real value. Re-playing the accepted dispatch with the
        same limits that Storage.execute_current_dispatch applies gives the SOC the unit will
        actually have.
        """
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
