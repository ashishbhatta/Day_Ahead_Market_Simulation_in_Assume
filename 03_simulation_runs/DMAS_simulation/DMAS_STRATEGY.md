# How the DMAS storage strategy works

This document explains how the agent `storage_dmas_safe` (`soc_safe_dmas.py`) decides when to buy and sell
for the PSH and BESS plants, with small examples you can check by hand. To run it, see `README.md`.

**In short:** once a day the agent looks at tomorrow's price forecast, calculates the most profitable
charging and discharging schedule, and sends it to the market as one order per 15-minute block. It only offers
energy that is certain to be in the storage, so every accepted order can be delivered.

Contents: [1. Daily routine](#1-daily-routine) · [2. Example plant](#2-example-plant) ·
[3. Choosing the schedule](#3-choosing-the-schedule) · [4. When trading pays](#4-when-trading-pays) ·
[5. Limit prices](#5-limit-prices) · [6. Delivery safety](#6-delivery-safety) ·
[7. A rejected order](#7-a-rejected-order) · [8. The real plants](#8-the-real-plants) ·
[9. A real day](#9-a-real-day-psh-2-january-2026) · [10. Limitations](#10-limitations) ·
[11. The equations](#11-the-equations)

## 1. Daily routine

Bids for a day are made at 22:00 the evening before. The agent then:

1. **Finds the real state of charge (SOC)** at the start of tomorrow, from all orders accepted so far.
2. **Reads the price forecast** for the 96 blocks of 15 minutes.
3. **Solves a linear program (LP)** that finds the schedule with the highest profit.
4. **Calculates two limit prices**: the most it will pay to buy, and the least it will accept to sell.
5. **Sends the orders**: a buy order for each charging block and a sell order for each discharging block.
   Blocks without a planned trade get no order.

The market is pay-as-clear: every accepted order is settled at the market clearing price (MCP), not at its limit price.

## 2. Example plant

Sections 3 to 7 use an invented plant with round numbers and six blocks of **1 hour** instead of 96 of 15 minutes.

| Property | Value |
|---|---|
| Storage capacity | 400 MWh, starts at 50 % SOC = 200 MWh |
| Charging | 125 MW, efficiency 80 % |
| Discharging | 90 MW, efficiency 90 % |
| SOC limits | 0 to 100 % |
| Variable costs | zero |
| Planned SOC at the end of the day | at least 50 % = 200 MWh |

Because of the losses, the energy traded differs from the change in the storage:

- **One hour of charging** buys 125 MWh and stores 125 × 0.8 = **+100 MWh**
- **One hour of discharging** sells 90 MWh and takes out 90 / 0.9 = **-100 MWh**

So to sell 90 MWh, the plant must buy 125 MWh. The round-trip efficiency is 0.8 × 0.9 = 0.72.

## 3. Choosing the schedule

| Hour | Forecast (INR/MWh) | Plan | Cash flow (INR) | Stored at the end (MWh) |
|---|---|---|---|---|
| Start | | | | 200 |
| 1 | 2,000 | **Buy** 125 MW | -250,000 | 300 |
| 2 | 3,000 | – | 0 | 300 |
| 3 | 6,000 | **Sell** 90 MW | +540,000 | 200 |
| 4 | 8,000 | **Sell** 90 MW | +720,000 | 100 |
| 5 | 5,000 | – | 0 | 100 |
| 6 | 2,500 | **Buy** 125 MW | -312,500 | 200 |
| **Total** | | | **+697,500** | |

The plan sells in the two most expensive hours and buys in the two cheapest. The second purchase, in hour 6, comes
after the sales: it refills the storage to 50 % for the next day.

Why not also sell in hour 5? The 200 MWh in the storage at the start of the day are already used by hours 3 and 4.
Section 6 explains this rule.

## 4. When trading pays

Buying 1 MWh gives back only 0.72 MWh to sell. The selling price must therefore be at least
1 / 0.72 = **1.39 times** the buying price.

| Cheapest hour | Most expensive hour | Ratio | Decision |
|---|---|---|---|
| 3,000 | 3,600 | 1.20 | No trade: buying costs 125 × 3,000 = 375,000, selling earns only 90 × 3,600 = 324,000 |
| 3,000 | 4,300 | 1.43 | Trade: 90 × 4,300 - 375,000 = **+12,000** |

The LP makes this comparison itself; there is no fixed price threshold to set. One exception: if the day starts below
the end-of-day target, the agent buys what it needs to reach the target, even without a profitable sale that day.

## 5. Limit prices

Each order needs a limit price. The agent uses one for all buy orders of the day and one for all sell orders:

```
buy limit  = average planned selling price × round-trip efficiency - charging cost
sell limit = average planned buying price  / round-trip efficiency + discharging cost
```

In the example (Section 3):

- Average selling price = (6,000 + 8,000) / 2 = 7,000, so **buy limit** = 7,000 × 0.72 = **5,040**
- Average buying price = (2,000 + 2,500) / 2 = 2,250, so **sell limit** = 2,250 / 0.72 = **3,125**

These are break-even prices. If the actual prices differ from the forecast:

| Order | Actual MCP | Result |
|---|---|---|
| Buy, limit 5,040 | 2,600 | Accepted; the plant pays 2,600 |
| Buy, limit 5,040 | 5,500 | Rejected; buying this expensively would lose money against the planned sales |
| Sell, limit 3,125 | 7,500 | Accepted; the plant receives 7,500 |
| Sell, limit 3,125 | 2,900 | Rejected; this would not recover the planned charging cost |

Limits are kept within the market's bid range of 1 to 10,000 INR/MWh.

## 6. Delivery safety

When the agent bids, it does not know which orders will be accepted. It therefore follows two levels through the day:

- **`e_low`**: the stored energy if *only the sell orders* are accepted. It must never fall below the minimum SOC.
- **`e_high`**: the stored energy if *only the buy orders* are accepted. It must never rise above the maximum SOC.

Whatever the market accepts, fully or partly, the real level lies between the two. For the plan in Section 3:

| End of hour | 1 | 2 | 3 | 4 | 5 | 6 | Limit |
|---|---|---|---|---|---|---|---|
| `e_high` (MWh) | 300 | 300 | 300 | 300 | 300 | 400 | max. 400 ✓ |
| All orders accepted (MWh) | 300 | 300 | 200 | 100 | 100 | 200 | |
| `e_low` (MWh) | 200 | 200 | 100 | 0 | 0 | 0 | min. 0 ✓ |

**The consequence:** energy bought today can be sold from tomorrow on, not later the same day.

**What this costs and what it prevents.** ASSUME's own `storage_energy_optimization_dmas_simple` has no such rule.
With the same forecast it also buys in hour 2 and sells in hour 5:

| | ASSUME's DMAS | Safe DMAS |
|---|---|---|
| Buys in hours | 1, 2, 6 | 1, 6 |
| Sells in hours | 3, 4, 5 | 3, 4 |
| Planned profit (INR) | 772,500 | 697,500 |
| Stored energy needed for the sales | 300 MWh | 200 MWh |
| If the purchases in hours 1 and 2 are rejected | only 200 MWh stored: **90 MWh sold but not delivered** | everything delivered |

The safe version gives up 75,000 INR of planned profit and never sells energy it might not have.

## 7. A rejected order

Suppose the actual price in hour 6 is 5,500. The buy order (limit 5,040) is rejected, and the day ends at
200 + 100 - 200 = **100 MWh (25 %)** instead of 200 MWh.

For the next day, the agent starts from the real 25 %. With the same forecast it plans:

| Hour | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| Forecast (INR/MWh) | 2,000 | 3,000 | 6,000 | 8,000 | 5,000 | 2,500 |
| Plan | Buy | – | – | Sell | – | Buy |
| Stored at the end (MWh) | 200 | 200 | 200 | 100 | 100 | 200 |

With only 100 MWh in the storage at the start, it sells in one hour (the best one) and buys in two, which brings the
SOC back to 50 %. Planned profit: 720,000 - 250,000 - 312,500 = **157,500 INR**. The new limits are
8,000 × 0.72 = 5,760 (buy) and 3,125 (sell).

Finding the real SOC matters because at 22:00 ASSUME still holds the *initial* SOC (50 %) for the next day. An agent
that trusted this value would offer two hours of sales, with enough energy guaranteed for only one.

## 8. The real plants

| | PSH | BESS |
|---|---|---|
| Power / capacity | 100 MW / 600 MWh | 100 MW / 400 MWh |
| Efficiency, charging / discharging | 0.83 / 0.89 | 0.95 / 0.95 |
| Round-trip efficiency | 0.739 | 0.903 |
| Allowed SOC | 1 to 100 % | 5 to 95 % |
| Selling price must exceed buying price by a factor of | **1.35** | **1.11** |
| One 15-min block of buying (25 MWh) stores | 20.75 MWh = 3.5 % SOC | 23.75 MWh = 5.9 % SOC |
| One 15-min block of selling (25 MWh) takes out | 28.09 MWh = 4.7 % SOC | 26.32 MWh = 6.6 % SOC |
| Most it can sell in a day that starts at 50 % SOC | 294 × 0.89 = **261.7 MWh**, about 10.5 blocks | 180 × 0.95 = **171 MWh**, about 6.8 blocks |

Variable costs are 0.1 INR/MWh each for charging and discharging. Planned trades below 0.1 MW, the IEX minimum bid,
are dropped. The end-of-day target is `final_soc: 0.5` in each case's `config.yaml`.

## 9. A real day: PSH, 2 January 2026

![Price forecast, accepted orders and state of charge of the PSH on 2 January 2026](dmas_example_day.png)

**Plan.** The agent sells in the morning and evening peaks and buys at the low price of 2,217.2 INR/MWh.

**Limit prices:**

- Buy: 7,713.5 (average planned selling price) × 0.7387 - 0.1 = **5,697.9 INR/MWh**
- Sell: 2,217.2 / 0.7387 + 0.1 = **3,001.6 INR/MWh**

**Result:**

| | Energy (MWh) | Average price (INR/MWh) | Amount (INR) |
|---|---|---|---|
| Sold | 261.66 | 7,616.0 | 1,992,807 |
| Bought | 353.05 | 2,217.2 | -782,772 |
| **Net** | | | **1,210,035** (× 1.6 = 1.94 M NPR) |

**The safety band** is fully used: `e_low` goes down to exactly 1 %, the PSH minimum. The real SOC stays well above it.

**One order was only partly accepted.** At 14:15 the plant asked for 100 MW and got 95.3 MW. The cheap supply (up to
2,217.2) was used up, and the next offer, biomass at 5,916.4, was above the buy limit of 5,697.9. The day therefore
ended at 49.8 % SOC instead of 50 %, and the next day's plan started from there.

**The plant also influences the price.** At 18:15 the MCP was 8,045 INR/MWh instead of the forecast 9,055, because the
plant's own sales replaced a more expensive generator.

### How often are orders accepted?

| Case | Sell orders fully accepted | Buy orders: fully / partly / rejected |
|---|---|---|
| PSH January | 262 of 262 | 331 / 35 / 110 |
| PSH June | 339 of 339 | 458 / 6 / 1 |
| BESS January | 221 of 221 | 249 / 4 / 0 |
| BESS June | 217 of 217 | 248 / 0 / 0 |

The PSH has higher losses than the BESS, so its buy limit is lower. In January, buyers with higher bids therefore often
used up the cheap supply before the PSH got its share.

Monthly and annual results are in `README.md` and `04_simulation_outputs\dmas\results_summary.md`.

## 10. Limitations

- **The forecast is nearly perfect.** It is the simulated MCP without storage, so the revenues are optimistic. Real
  forecasts would be less accurate.
- **The agent ignores its own effect on the price** when planning (see 18:15 in Section 9).
- **It plans one day at a time.** It does not keep energy for a better price the day after.
- **One limit price per day and side.** All buy orders of a day share one price, and so do all sell orders.
- **Same-day resale is excluded**, which costs some profit (Section 6).

## 11. The equations

For each block *t* of length Δt (0.25 h), with price forecast p, charging power c and discharging power d (both in MW at
the grid), variable costs k_c and k_d, efficiencies η_c and η_d, and starting energy E0:

```
maximise   Σ Δt · [ (p(t) - k_d) · d(t) - (p(t) + k_c) · c(t) ]

subject to 0 ≤ c(t) ≤ maximum charging power
           0 ≤ d(t) ≤ maximum discharging power
           e_low(t)  = e_low(t-1)  - Δt · d(t) / η_d  ≥ minimum energy     (before the first block: E0)
           e_high(t) = e_high(t-1) + Δt · c(t) · η_c  ≤ maximum energy     (before the first block: E0)
           e_low(end) + e_high(end) - E0 ≥ target energy at the end of the day
```

The left side of the last line is the planned energy if all orders are accepted. If one day is too short to reach the
target, the target is lowered to what can be reached.

| Step | Code |
|---|---|
| Real SOC at the start of the day | `prepare_day()` in `..\common\storage_soc.py` |
| LP | `optimize_schedule()` in `soc_safe_dmas.py` |
| Limit prices and orders | `bid_prices()` and `_simple_orders()` in ASSUME, `assume\strategies\dmas_storage_simple.py` |
| Options | `bidding_strategy_params` in each case's `config.yaml` |
