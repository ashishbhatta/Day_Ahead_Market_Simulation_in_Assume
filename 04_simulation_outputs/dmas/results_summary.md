# Results summary, agent 'dmas' (executed dispatch, calendar month)

case                           iex2026_jan_psh iex2026_jan_bess iex2026_jun_psh iex2026_jun_bess
month                                      jan              jan             jun              jun
plant                                      psh             bess             psh             bess
slots_expected                            2976             2976            2880             2880
missing_price_slots                          0                0               0                0
missing_dispatch_slots                       0                0               0                0
charging_slots                             360              245             449              240
discharging_slots                          251              214             328              210
idle_slots                                2365             2517            2103             2430
E_charged_MWh                           7985.7          5774.68        10548.58          5684.21
E_discharged_MWh                       5907.31          5211.65         7792.23           5130.0
E_ch_per_E_dis                           1.352            1.108           1.354            1.108
gross_revenue_M_NPR                      67.18            59.72           98.21            65.91
charging_cost_M_NPR                      28.48            23.53           39.01            21.67
net_revenue_M_NPR                         38.7            36.19            59.2            44.24
avg_purchase_price_NPR_MWh              3566.0           4074.7          3698.1           3811.9
avg_selling_price_NPR_MWh              11371.9          11458.1         12603.4          12848.5
equivalent_full_cycles                    9.94            14.48           13.12            14.25
mean_MCP_INR_MWh                       4850.08          4875.51         4845.65           4848.4
SOC_start_pct                             50.0             50.0            50.0             50.0
SOC_end_pct                              48.45             50.0            50.0             50.0
initial_SOC_correction_M_NPR             -0.06              0.0             0.0              0.0
net_revenue_adjusted_M_NPR               38.64            36.19            59.2            44.24
SOC_violation_slots                          0                0               0                0
energy_balance_residual_MWh                0.0            0.002          -0.003            0.002
accepted_vs_executed_MWh                   0.0              0.0             0.0              0.0
check_no_missing_slots                    True             True            True             True
check_soc_within_limits                   True             True            True             True
check_energy_balance_closes               True             True            True             True
check_accepted_equals_executed            True             True            True             True
check_below_price_cap_bound               True             True            True             True
ALL_CHECKS_PASS                           True             True            True             True

# Annual (345 operating days, adjusted net revenue)

plant                    PSH    BESS
annual_earning_M_NPR   553.4   454.9
ARR_M_NPR             2122.0  1915.0
revenue_gap_M_NPR     1568.6  1460.1

# Comparison of the agents

            agent plant  annual_earning_M_NPR  ARR_M_NPR  revenue_gap_M_NPR
heuristic (paper)   PSH                 283.0     2122.0             1839.0
heuristic (paper)  BESS                 283.7     1915.0             1631.3
             dmas   PSH                 553.4     2122.0             1568.6
             dmas  BESS                 454.9     1915.0             1460.1
