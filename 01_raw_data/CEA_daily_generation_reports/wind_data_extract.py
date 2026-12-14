
import pandas as pd
from pathlib import Path
from openpyxl import load_workbook

# CEA daily reports (Report-*.xlsx) are bundled in the same folder as this script
folder = Path(__file__).resolve().parent
files = sorted(folder.glob("Report-*.xlsx"))

data = []

for file in files:
    try:
        wb = load_workbook(
            file,
            data_only=True,
            read_only=True
        )
        ws = wb["Generation"]

        # Date from B5
        date = ws["B5"].value

        generation = None
        found_row = None

        # Search only column A, starting from row 7
        for row_num in range(7, ws.max_row + 1):
            label = ws.cell(row=row_num, column=1).value

            if label and "all india" in str(label).lower():
                found_row = row_num

                # Column B = daily wind generation (MU)
                generation = ws.cell(
                    row=found_row,
                    column=2
                ).value
                break

        if found_row is None:
            print(f"All India data row not found: {file.name}")

        data.append({
            "Date": date,
            "Wind Generation (MU)": generation,
            "Source File": file.name
        })

        wb.close()

    except Exception as e:
        print(f"Error reading {file.name}: {e}")

df = pd.DataFrame(data)

# Convert dates and generation values
df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
df["Wind Generation (MU)"] = pd.to_numeric(
    df["Wind Generation (MU)"], errors="coerce"
)

df = df.sort_values("Date")

# Export the consolidated file
# Written to a separate file: Daily_Wind_Generation.xlsx in this folder is the hand-edited workbook
# (installed capacity and availability factor added) and must not be overwritten.
output = folder / "Daily_Wind_Generation_extracted.xlsx"
df.to_excel(output, index=False)

print("\nFiles processed:", len(files))
print(
    "Valid wind values:",
    df["Wind Generation (MU)"].notna().sum()
)
print(df.head())
print("Saved to:", output)
