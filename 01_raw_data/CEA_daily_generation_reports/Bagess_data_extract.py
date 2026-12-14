import pandas as pd
from pathlib import Path
from openpyxl import load_workbook

# CEA daily reports (Report-*.xlsx) are bundled in the same folder as this script
folder = Path(__file__).resolve().parent
files = sorted(folder.glob("Report-*.xlsx"))

data = []

for file in files:
    try:
        wb = load_workbook(file, data_only=True, read_only=True)
        ws = wb["Generation"]

        date = ws["B5"].value
        biomass_generation = ws["D47"].value

        data.append({
            "Date": date,
            "Biomass Generation (MU)": biomass_generation,
            "Source File": file.name
        })

        wb.close()

    except Exception as e:
        print(f"Error reading {file.name}: {e}")

df = pd.DataFrame(data)

df["Date"] = pd.to_datetime(
    df["Date"], errors="coerce", format="mixed"
)
df["Biomass Generation (MU)"] = pd.to_numeric(
    df["Biomass Generation (MU)"], errors="coerce"
)

df = df.sort_values("Date")

# Written to a separate file: Daily_Biomass_Generation.xlsx in this folder is the hand-edited workbook
# (installed capacity and availability factor added) and must not be overwritten.
output = folder / "Daily_Biomass_Generation_extracted.xlsx"
df.to_excel(output, index=False)

print("Files processed:", len(files))
print(
    "Valid biomass values:",
    df["Biomass Generation (MU)"].notna().sum()
)
print(df.head())
print("Saved to:", output)
