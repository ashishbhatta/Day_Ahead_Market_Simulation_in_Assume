#!/usr/bin/env python
# coding: utf-8
import os
import pandas as pd
import numpy as np

# Get the folder containing this Python script
script_folder = os.path.dirname(os.path.abspath(__file__))

# Read CSV from the same folder
csv_path = os.path.join(script_folder, "market_orders.csv")
df = pd.read_csv(csv_path)

possible_ids = ["Storage Nepal", "Nepal_BESS", "BESS Nepal"]
found_ids = [uid for uid in possible_ids if uid in df["unit_id"].values]

if not found_ids:
    raise ValueError(f"No storage unit found. Available unit_ids: {df['unit_id'].unique()}")

row_id = found_ids[0]
print(f"Selected unit_id: {row_id}")
df_storage_only= df[df["unit_id"] == row_id].copy()
df_storage_only["start_time"] = pd.to_datetime(df_storage_only["start_time"])
df_storage_only.set_index("start_time")
df_storage_only.sort_index
start_date = df_storage_only["start_time"].min()
end_date = df_storage_only["start_time"].max()
no_of_slots = df_storage_only.shape[0] #Here the index row is not counted.
slots_discharging = (df_storage_only['accepted_volume'] > 0).sum()
slots_charging = (df_storage_only['accepted_volume'] < 0).sum()
slots_not_scheduled = (df_storage_only['accepted_volume'] == 0).sum()
hours_discharging = slots_discharging/4
hours_charging = slots_charging/4
hours_not_scheduled = slots_not_scheduled/4
actual_hours = (end_date - start_date) / pd.Timedelta(hours=1)
slots = actual_hours*4
slots_when_soc_less_than_limit =  slots - (slots_discharging+slots_charging+slots_not_scheduled)
hours_when_soc_less_than_limit =  slots_when_soc_less_than_limit / 4
summary_text = (
    f"Simulation starts : {start_date}\n"
    f"Simulation ends : {end_date}\n"
    f"----------------------------------------------------------------\n"
    f"total number of hours between start and end date is {actual_hours}\n"
    f"total number of slots between start and end date is {slots:.0f}.\n"
    f"number of slots in the market_order.csv file is {no_of_slots}.\n"
    f"number of hours in the market_order.csv file is {no_of_slots/4}\n"       

    f"----------------------------------------------------------------\n"
    f"Total slots storage is not schedule (P=0) is {slots_not_scheduled}.\n"
    f"Total slots storage is charging (P<0) is {slots_charging}\n"
    f"Total slots storage is discharging (P>0) is {slots_discharging}.\n"
    f"Total slots storage has SOC out of limit {slots_when_soc_less_than_limit}.\n"  
    f"----------------------------------------------------------------\n"
    f"Total hours storage is not schedule (P=0) is {hours_not_scheduled}.\n"
    f"Total hours storage is charging (P<0) is {hours_charging}\n"
    f"Total hours storage is discharging (P>0) is {hours_discharging}.\n"
    f"Total hours storage has SOC out of limit {hours_when_soc_less_than_limit}\n"  
)
print(summary_text)
with open(os.path.join(script_folder, "summary.txt"), "w", encoding="utf-8") as file:
    file.write(summary_text)

df_storage_only["charging/discharging energy"] =  df_storage_only["accepted_volume"]*0.25
df_storage_only["charging/discharging cost"]  = df_storage_only["accepted_price"] * df_storage_only["accepted_volume"] * 0.25

col = df_storage_only["charging/discharging energy"]
Total_discharging_energy = col[col > 0].sum()
Total_charging_energy = col[col < 0].sum()

col = df_storage_only["charging/discharging cost"]
Total_discharging_cost = col[col > 0].sum()  # Changed < 0 to > 0
Total_charging_cost = col[col < 0].sum()

summary_text =(
    f"Total charging energy: {Total_charging_energy:.2f}\n"
    f"Total discharging energy: {Total_discharging_energy:.2f}\n"
    f"Sum of charging and discharging energy: {Total_charging_energy + Total_discharging_energy :.2f}\n"
    f"----------------------------------------\n"
    f"Total charging cost: {Total_charging_cost:.2f} INR\n"
    f"Total discharging cost: {Total_discharging_cost:.2f} INR\n"
    f"Arbitrage revenue: = {Total_discharging_cost + Total_charging_cost:.2f} INR \n"
    f"----------------------------------------\n"
    f"Total charging cost: {Total_charging_cost/10**6*1.6:.2f} million NPR\n"
    f"Total discharging cost: {Total_discharging_cost/10**6*1.6:.2f} million NPR\n"
    f"Arbitrage revenue: = {(Total_discharging_cost + Total_charging_cost)/10**6*1.6:.2f} million NPR"
)

print(summary_text)
with open(os.path.join(script_folder, "summary.txt"), "a", encoding="utf-8") as file:
    file.write("\n" + summary_text)

