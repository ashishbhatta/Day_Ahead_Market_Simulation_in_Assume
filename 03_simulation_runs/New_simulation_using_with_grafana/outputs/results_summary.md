# Results summary (executed dispatch, calendar month)

case                           iex2026_jan_psh iex2026_jan_bess iex2026_jun_psh iex2026_jun_bess
month                                      jan              jan             jun              jun
plant                                      psh             bess             psh             bess
slots_expected                            2976             2976            2880             2880
missing_price_slots                          0                0               0                0
missing_dispatch_slots                       0                0               0                0
charging_slots                             190              210             346              194
discharging_slots                          151              193             253              170
idle_slots                                2635             2573            2281             2516
E_charged_MWh                          4101.83          4695.02         8138.93          4436.89
E_discharged_MWh                       3291.68          4352.02         6005.49          3863.89
E_ch_per_E_dis                           1.246            1.079           1.355            1.148
gross_revenue_M_NPR                      31.75            41.51           63.03            40.76
charging_cost_M_NPR                      14.55            16.66           28.21            15.65
net_revenue_M_NPR                         17.2            24.85           34.82            25.11
avg_purchase_price_NPR_MWh              3547.5           3547.5          3466.3           3528.2
avg_selling_price_NPR_MWh               9646.7           9538.2         10495.4          10549.5
equivalent_full_cycles                    5.54            12.09           10.11            10.73
mean_MCP_INR_MWh                       4846.85          4844.53         4833.19          4831.93
SOC_start_pct                             50.0             50.0            50.0             50.0
SOC_end_pct                                1.0             19.8           51.26            86.95
initial_SOC_correction_M_NPR             -2.03            -0.89            0.05             1.09
net_revenue_adjusted_M_NPR               15.17            23.97           34.87            26.19
SOC_violation_slots                          0                0               0                0
energy_balance_residual_MWh               -0.0           -0.001             0.0              0.0
accepted_vs_executed_MWh                   0.0              0.0             0.0              0.0
check_no_missing_slots                    True             True            True             True
check_soc_within_limits                   True             True            True             True
check_energy_balance_closes               True             True            True             True
check_accepted_equals_executed            True             True            True             True
check_below_price_cap_bound               True             True            True             True
ALL_CHECKS_PASS                           True             True            True             True

# Annual (345/61 x (Jan + Jun) = 345 operating days, adjusted net revenue)

plant                           PSH    BESS
annual_earning_M_NPR          283.0   283.7
ARR_M_NPR                    2122.0  1915.0
revenue_gap_M_NPR            1839.0  1631.3
optimal_bound_M_NPR (/0.85)   333.0   333.8
remaining_gap_M_NPR          1789.0  1581.2
