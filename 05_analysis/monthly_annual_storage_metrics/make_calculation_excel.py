"""Build storage_revenue_calculation.xlsx (in this folder) with live Excel formulas.

The workbook shows the same calculation as monthly_storage_metrics.py and annual_storage_metrics.py:
every 15-min block of each case (MCP, executed power, SOC as input data; energy, revenue and cost as
formulas), the monthly table, and the annual earning / discharge / ARR / revenue gap.

Input data are read in place (nothing is copied):
  04_simulation_outputs/<case>_iex_dam/market_meta.csv, unit_dispatch.csv
  03_simulation_runs/Heuristic_simulation/<case>/storage_units.csv

Requires pandas and openpyxl (pip install openpyxl if it is missing).
Usage:  python make_calculation_excel.py
The formulas have no stored values until the file is opened in Excel, which calculates them on
opening (press Save once in Excel to store the values).
"""
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

FOLDER = Path(__file__).resolve().parent
ROOT = next(p for p in FOLDER.parents if (p / "04_simulation_outputs").is_dir())   # project folder
RESULTS = ROOT / "04_simulation_outputs"
CASES_DIR = ROOT / "03_simulation_runs" / "Heuristic_simulation"
OUT = FOLDER / "storage_revenue_calculation.xlsx"

MONTHS = {"Jan": ("2026-01-01", "2026-02-01"), "Jun": ("2026-06-01", "2026-07-01")}
PLANTS = {"PSH": "psh", "BESS": "bess"}
CASES = [(p, m) for m in MONTHS for p in PLANTS]          # PSH Jan, BESS Jan, PSH Jun, BESS Jun

F = "Arial"
BLUE, GREEN, BLACK = Font(name=F, color="0000FF"), Font(name=F, color="008000"), Font(name=F)
BOLD = Font(name=F, bold=True)
TITLE = Font(name=F, bold=True, size=14)
HDR_FILL = PatternFill("solid", fgColor="D9E1F2")
KEY_FILL = PatternFill("solid", fgColor="FFF2CC")
thin = Side(style="thin", color="BFBFBF")
BOX = Border(left=thin, right=thin, top=thin, bottom=thin)
WRAP = Alignment(wrap_text=True, vertical="top")

wb = Workbook()


def hdr(ws, row, values, col=1):
    for i, v in enumerate(values):
        c = ws.cell(row=row, column=col + i, value=v)
        c.font, c.fill, c.border = BOLD, HDR_FILL, BOX
        c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")


def put(ws, ref, value, font=BLACK, fmt=None, comment=None, fill=None):
    c = ws[ref]
    c.value, c.font = value, font
    if fmt:
        c.number_format = fmt
    if comment:
        c.comment = Comment(comment, "analysis")
    if fill:
        c.fill = fill
    return c


# ------------------------------------------------------------------ README sheet
ws = wb.active
ws.title = "README"
ws.column_dimensions["A"].width = 120
lines = [
    ("Monthly and annual operation and revenue of the PSH and BESS (IEX DAM, Jan and Jun 2026)", TITLE),
    ("", BLACK),
    ("Sheets", BOLD),
    ("Parameters - conversion rate, block length, operating days, storage parameters and ARR inputs.", BLACK),
    ("PSH_Jan, BESS_Jan, PSH_Jun, BESS_Jun - every 15-min block of the calendar month: simulated MCP, executed "
     "power and SOC (input data), with block energy, revenue and cost calculated by formulas. Summary at the top.", BLACK),
    ("Monthly - monthly table of the paper (Table discharge_comparison), all formulas linked to the block sheets.", BLACK),
    ("Annual - annual earning, annual discharge, revenue gap and ARR recovered (Eq. net_annual_revenue).", BLACK),
    ("", BLACK),
    ("Colour code", BOLD),
    ("Blue text = input data / assumption (hardcoded).  Black text = formula.  Green text = link to another sheet.  "
     "Yellow fill = key result.", BLACK),
    ("", BLACK),
    ("Source of the input data (inside the project folder)", BOLD),
    ("MCP (INR/MWh): 04_simulation_outputs\\<case>_iex_dam\\market_meta.csv, column price "
     "(one value per 15-min product).", BLACK),
    ("Executed power (MW, + discharge / - charge) and SOC (fraction): 04_simulation_outputs\\"
     "<case>_iex_dam\\unit_dispatch.csv, columns power and soc of the storage unit.", BLACK),
    ("Storage parameters: 03_simulation_runs\\Heuristic_simulation\\<case>\\storage_units.csv.", BLACK),
    ("Cases: iex2026_jan_psh, iex2026_jan_bess, iex2026_jun_psh, iex2026_jun_bess.", BLACK),
    ("", BLACK),
    ("Formulas (dt = 0.25 h, 1 INR = 1.6 NPR)", BOLD),
    ("Discharged energy in block = MAX(P, 0) x dt;  charged energy in block = MAX(-P, 0) x dt   (MWh)", BLACK),
    ("Block revenue = discharged energy x MCP x 1.6;  block cost = charged energy x MCP x 1.6   (NPR)", BLACK),
    ("Net revenue = gross discharge revenue - charging cost", BLACK),
    ("Average purchase price = charging cost / charged energy;  average selling price = gross revenue / discharged energy", BLACK),
    ("Equivalent full cycles = discharged energy / ((SOC_max - SOC_min) x capacity)", BLACK),
    ("Initial-SOC correction = (SOC_end - SOC_start) x capacity x eta_dis x mean MCP x 1.6   (paper Eq. initial_soc_correction)", BLACK),
    ("Adjusted net revenue = net revenue + initial-SOC correction", BLACK),
    ("Annual earning = (345/61) x (adjusted net revenue Jan + Jun);  annual discharge = (345/61) x (discharged energy Jan + Jun)", BLACK),
    ("ARR = operating days x hours per day x power (kW) x LCOS;  revenue gap = ARR - annual earning", BLACK),
    ("", BLACK),
    ("SOC_end is the SOC at 00:00 of the first day after the month (1 Feb / 1 Jul); it is entered in the summary of each "
     "block sheet because that time stamp lies outside the month.", BLACK),
    ("Same calculation as monthly_storage_metrics.py and annual_storage_metrics.py in this folder (see README.md).", BLACK),
]
for i, (t, f) in enumerate(lines, 1):
    c = ws.cell(row=i, column=1, value=t)
    c.font, c.alignment = f, WRAP

# ------------------------------------------------------------------ Parameters sheet
ps = wb.create_sheet("Parameters")
for col, w in zip("ABCDE", (44, 14, 14, 16, 60)):
    ps.column_dimensions[col].width = w
put(ps, "A1", "Parameters", TITLE)
hdr(ps, 3, ["General", "Value", "", "Unit", "Source / note"])
general = [
    ("INR to NPR", 1.6, "NPR/INR", "Fixed exchange rate used in the paper"),
    ("Block length dt", 0.25, "h", "15-min IEX DAM blocks"),
    ("Operating days per year", 345, "days", "365 days less 20 days of outage (LCOS / ARR assessment)"),
    ("Simulated days", 61, "days", "31 (January) + 30 (June)"),
]
for i, (name, val, unit, note) in enumerate(general, 4):
    put(ps, f"A{i}", name)
    put(ps, f"B{i}", val, BLUE)
    put(ps, f"D{i}", unit)
    put(ps, f"E{i}", note)
put(ps, "A8", "Scaling factor N_op = operating days / simulated days")
put(ps, "B8", "=B6/B7", fmt="0.000")
put(ps, "D8", "-")
put(ps, "E8", "Paper Eq. net_annual_revenue")
P = {"rate": "Parameters!$B$4", "dt": "Parameters!$B$5", "nop": "Parameters!$B$8"}

hdr(ps, 10, ["Storage parameters", "PSH", "BESS", "Unit", "Source / note"])
par_rows = {}
storage = {p: pd.read_csv(CASES_DIR / f"iex2026_jan_{k}" / "storage_units.csv").iloc[0] for p, k in PLANTS.items()}
items = [
    ("name", "Unit name in the simulation", None, "-"),
    ("capacity", "Energy capacity", "#,##0", "MWh"),
    ("efficiency_charge", "Charging efficiency", "0.00", "-"),
    ("efficiency_discharge", "Discharging efficiency", "0.00", "-"),
    ("min_soc", "Minimum SOC", "0%", "-"),
    ("max_soc", "Maximum SOC", "0%", "-"),
    ("max_power_discharge", "Rated power", "#,##0", "MW"),
]
r = 11
for key, label, fmt, unit in items:
    put(ps, f"A{r}", label)
    for col, p in zip("BC", PLANTS):
        v = storage[p][key]
        put(ps, f"{col}{r}", v if isinstance(v, str) else float(v), BLUE, fmt)
    put(ps, f"D{r}", unit)
    put(ps, f"E{r}", "storage_units.csv (identical in Jan and Jun cases)")
    par_rows[key] = r
    r += 1
put(ps, f"A{r}", "Usable energy = (SOC_max - SOC_min) x capacity")
for col in "BC":
    put(ps, f"{col}{r}", f"=({col}{par_rows['max_soc']}-{col}{par_rows['min_soc']})*{col}{par_rows['capacity']}", fmt="#,##0")
put(ps, f"D{r}", "MWh")
par_rows["usable"] = r

r += 2
hdr(ps, r, ["Annual revenue requirement (ARR)", "PSH", "BESS", "Unit", "Source / note"])
arr_items = [
    ("Operating days", "=$B$6", "=$B$6", "#,##0", "days", "Same as above"),
    ("Full-power discharge hours per day H", 6, 4, "0", "h", "Paper Section 3 (ARR): 6 h for PSH, 4 h for BESS"),
    ("Power P", 100000, 100000, "#,##0", "kW", "100 MW"),
    ("LCOS", 10.25, 13.875, "0.000", "NPR/kWh", "Paper: PSH 10.25 NPR/kWh; BESS 92.5 USD/MWh = 13.875 NPR/kWh"),
]
r += 1
arr_first = r
for label, vb, vc, fmt, unit, note in arr_items:
    put(ps, f"A{r}", label)
    put(ps, f"B{r}", vb, BLACK if str(vb).startswith("=") else BLUE, fmt)
    put(ps, f"C{r}", vc, BLACK if str(vc).startswith("=") else BLUE, fmt)
    put(ps, f"D{r}", unit)
    put(ps, f"E{r}", note)
    r += 1
put(ps, f"A{r}", "ARR = days x H x P x LCOS / 1e6 (rounded)")
for col in "BC":
    put(ps, f"{col}{r}", f"=ROUND(PRODUCT({col}{arr_first}:{col}{arr_first + 3})/1000000,0)", fmt="#,##0.0")
put(ps, f"D{r}", "M NPR/yr")
put(ps, f"E{r}", "Rounded to whole M NPR as in the paper (2,121.75 -> 2,122; 1,914.75 -> 1,915)")
par_rows["arr"] = r


def par(plant, key):
    return f"Parameters!${'B' if plant == 'PSH' else 'C'}${par_rows[key]}"


# ------------------------------------------------------------------ block sheets
FIRST = 16  # first data row of the block table
summary_refs = {}
for plant, month in CASES:
    case = f"iex2026_{month.lower()}_{PLANTS[plant]}"
    res = RESULTS / f"{case}_iex_dam"
    start, end = (pd.Timestamp(x) for x in MONTHS[month])
    slots = pd.date_range(start, end - pd.Timedelta("15min"), freq="15min")
    name = storage[plant]["name"]

    meta = pd.read_csv(res / "market_meta.csv", parse_dates=["product_start"])
    price = meta.groupby("product_start")["price"].first().reindex(slots)
    ud = pd.read_csv(res / "unit_dispatch.csv", parse_dates=["time"])
    ud = ud[ud["unit"] == name].set_index("time").sort_index()
    ud = ud[~ud.index.duplicated(keep="last")]
    power = ud["power"].reindex(slots).fillna(0.0)
    soc = ud["soc"].reindex(slots)
    soc_end = float(ud["soc"].get(end, ud["soc"].loc[:end].iloc[-1]))
    assert price.notna().all()

    sh = f"{plant}_{month}"
    ws = wb.create_sheet(sh)
    n = len(slots)
    last = FIRST + n - 1
    widths = (19, 13, 12, 10, 14, 14, 16, 16)
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.column_dimensions["J"].width = 70

    put(ws, "A1", f"{plant} - {month} 2026: 15-min blocks of the calendar month ({case})", TITLE)
    put(ws, "A2", f"Input data (blue) from 04_simulation_outputs\\{case}_iex_dam "
                  "(market_meta.csv, unit_dispatch.csv)")
    hdr(ws, 4, ["Summary", "Value", "Unit"])
    rng = lambda col: f"{col}{FIRST}:{col}{last}"
    summ = [
        ("blocks", "Blocks in month", f"=COUNT({rng('B')})", "0", "-"),
        ("e_ch", "Charged energy", f"=SUM({rng('F')})", "#,##0.0", "MWh"),
        ("e_dis", "Discharged energy", f"=SUM({rng('E')})", "#,##0.0", "MWh"),
        ("gross", "Gross discharge revenue", f"=SUM({rng('G')})", "#,##0", "NPR"),
        ("cost", "Charging cost", f"=SUM({rng('H')})", "#,##0", "NPR"),
        ("mean_mcp", "Mean MCP", f"=AVERAGE({rng('B')})", "#,##0.00", "INR/MWh"),
        ("soc_start", "SOC at start of month", f"=D{FIRST}", "0.000%", "-"),
        ("soc_end", "SOC at end of month", soc_end, "0.000%", "-"),
    ]
    refs = {}
    for i, (key, label, val, fmt, unit) in enumerate(summ, 5):
        put(ws, f"A{i}", label)
        font = BLUE if not str(val).startswith("=") else BLACK
        note = None
        if key == "soc_end":
            note = f"SOC of {name} at {end:%Y-%m-%d %H:%M} in unit_dispatch.csv (first time stamp after the month)."
        put(ws, f"B{i}", val, font, fmt, note)
        put(ws, f"C{i}", unit)
        refs[key] = f"'{sh}'!$B${i}"
    summary_refs[(plant, month)] = refs

    hdr(ws, FIRST - 1, ["Block start", "MCP (INR/MWh)", "Power (MW)", "SOC", "Discharged (MWh)",
                         "Charged (MWh)", "Revenue (NPR)", "Cost (NPR)"])
    ws["J15"] = "Power: + discharging, - charging.  E = MAX(+-P,0) x dt;  revenue/cost = E x MCP x INR-to-NPR rate."
    ws["J15"].font = BLACK
    for k, t in enumerate(slots):
        row = FIRST + k
        c = ws.cell(row=row, column=1, value=t.to_pydatetime()); c.number_format = "yyyy-mm-dd hh:mm"; c.font = BLUE
        c = ws.cell(row=row, column=2, value=float(price.iloc[k])); c.number_format = "#,##0.00"; c.font = BLUE
        c = ws.cell(row=row, column=3, value=float(power.iloc[k])); c.number_format = "0.00"; c.font = BLUE
        c = ws.cell(row=row, column=4, value=float(soc.iloc[k])); c.number_format = "0.000%"; c.font = BLUE
        c = ws.cell(row=row, column=5, value=f"=MAX(C{row},0)*{P['dt']}"); c.number_format = "0.00"; c.font = BLACK
        c = ws.cell(row=row, column=6, value=f"=MAX(-C{row},0)*{P['dt']}"); c.number_format = "0.00"; c.font = BLACK
        c = ws.cell(row=row, column=7, value=f"=E{row}*B{row}*{P['rate']}"); c.number_format = "#,##0"; c.font = BLACK
        c = ws.cell(row=row, column=8, value=f"=F{row}*B{row}*{P['rate']}"); c.number_format = "#,##0"; c.font = BLACK
    ws.freeze_panes = f"A{FIRST}"

# ------------------------------------------------------------------ Monthly sheet
ms = wb.create_sheet("Monthly")
ms.column_dimensions["A"].width = 40
for col in "BCDE":
    ms.column_dimensions[col].width = 14
ms.column_dimensions["F"].width = 75
put(ms, "A1", "Monthly operation and revenue (calendar month, executed dispatch)", TITLE)
hdr(ms, 3, ["Quantity"] + [f"{p} {m}" for p, m in CASES] + ["Formula"])
mrows = [
    ("e_ch", "Charged energy (MWh)", "#,##0.0", "Sum of charged energy of all blocks"),
    ("e_dis", "Discharged energy (MWh)", "#,##0.0", "Sum of discharged energy of all blocks"),
    ("gross", "Gross discharge revenue (M NPR)", "0.00", "Sum of block revenue / 1e6"),
    ("cost", "Charging cost (M NPR)", "0.00", "Sum of block cost / 1e6"),
    ("net", "Net revenue (M NPR)", "0.00", "Gross revenue - charging cost"),
    ("p_buy", "Average purchase price (NPR/MWh)", "#,##0.0", "Charging cost / charged energy"),
    ("p_sell", "Average selling price (NPR/MWh)", "#,##0.0", "Gross revenue / discharged energy"),
    ("efc", "Equivalent full cycles", "0.00", "Discharged energy / usable energy (Parameters)"),
    ("soc_start", "SOC at start of month (%)", "0.0%", "SOC of the first block"),
    ("soc_end", "SOC at end of month (%)", "0.0%", "SOC at 00:00 after the month"),
    ("mean_mcp", "Mean MCP (INR/MWh)", "#,##0.00", "Average MCP of the month"),
    ("dr", "Initial-SOC correction (M NPR)", "+0.00;-0.00;0.00",
     "(SOC_end - SOC_start) x capacity x eta_dis x mean MCP x INR-to-NPR / 1e6"),
    ("adj", "Adjusted net revenue (M NPR)", "0.00", "Net revenue + initial-SOC correction"),
]
mrow = {key: 4 + i for i, (key, *_r) in enumerate(mrows)}
for key, label, fmt, note in mrows:
    r = mrow[key]
    put(ms, f"A{r}", label)
    put(ms, f"F{r}", note)
    for j, (plant, month) in enumerate(CASES):
        col = "BCDE"[j]
        s = summary_refs[(plant, month)]
        R = lambda k: f"{col}{mrow[k]}"
        f, font = {
            "e_ch": (f"={s['e_ch']}", GREEN),
            "e_dis": (f"={s['e_dis']}", GREEN),
            "gross": (f"={s['gross']}/1000000", GREEN),
            "cost": (f"={s['cost']}/1000000", GREEN),
            "net": (f"={R('gross')}-{R('cost')}", BLACK),
            "p_buy": (f"={R('cost')}*1000000/{R('e_ch')}", BLACK),
            "p_sell": (f"={R('gross')}*1000000/{R('e_dis')}", BLACK),
            "efc": (f"={R('e_dis')}/{par(plant, 'usable')}", BLACK),
            "soc_start": (f"={s['soc_start']}", GREEN),
            "soc_end": (f"={s['soc_end']}", GREEN),
            "mean_mcp": (f"={s['mean_mcp']}", GREEN),
            "dr": (f"=({R('soc_end')}-{R('soc_start')})*{par(plant, 'capacity')}*{par(plant, 'efficiency_discharge')}"
                   f"*{R('mean_mcp')}*{P['rate']}/1000000", BLACK),
            "adj": (f"={R('net')}+{R('dr')}", BLACK),
        }[key]
        put(ms, f"{col}{r}", f, font, fmt, fill=KEY_FILL if key == "adj" else None)

# ------------------------------------------------------------------ Annual sheet
an = wb.create_sheet("Annual")
an.column_dimensions["A"].width = 44
for col in "BC":
    an.column_dimensions[col].width = 14
an.column_dimensions["D"].width = 70
put(an, "A1", "Annual earning and annual discharge (345 operating days)", TITLE)
hdr(an, 3, ["Quantity", "PSH", "BESS", "Formula"])
col_of = {("PSH", "Jan"): "B", ("BESS", "Jan"): "C", ("PSH", "Jun"): "D", ("BESS", "Jun"): "E"}
arows = [
    ("adj_jan", "Adjusted net revenue Jan (M NPR)", "0.00", "Monthly sheet"),
    ("adj_jun", "Adjusted net revenue Jun (M NPR)", "0.00", "Monthly sheet"),
    ("dis_jan", "Discharged energy Jan (MWh)", "#,##0.0", "Monthly sheet"),
    ("dis_jun", "Discharged energy Jun (MWh)", "#,##0.0", "Monthly sheet"),
    ("nop", "Scaling factor N_op = 345/61", "0.000", "Parameters sheet"),
    ("earn", "Annual earning (M NPR/yr)", "#,##0.0", "N_op x (adjusted net revenue Jan + Jun)"),
    ("dis", "Annual discharge (GWh/yr)", "#,##0.0", "N_op x (discharged energy Jan + Jun) / 1000"),
    ("arr", "ARR (M NPR/yr)", "#,##0.0", "Parameters sheet"),
    ("gap", "Revenue gap (M NPR/yr)", "#,##0.0", "ARR - annual earning"),
    ("rec", "ARR recovered (%)", "0.0%", "Annual earning / ARR"),
]
arow = {key: 4 + i for i, (key, *_r) in enumerate(arows)}
for key, label, fmt, note in arows:
    r = arow[key]
    put(an, f"A{r}", label)
    put(an, f"D{r}", note)
    for col, plant in zip("BC", PLANTS):
        R = lambda k: f"{col}{arow[k]}"
        f, font = {
            "adj_jan": (f"=Monthly!{col_of[(plant, 'Jan')]}{mrow['adj']}", GREEN),
            "adj_jun": (f"=Monthly!{col_of[(plant, 'Jun')]}{mrow['adj']}", GREEN),
            "dis_jan": (f"=Monthly!{col_of[(plant, 'Jan')]}{mrow['e_dis']}", GREEN),
            "dis_jun": (f"=Monthly!{col_of[(plant, 'Jun')]}{mrow['e_dis']}", GREEN),
            "nop": (f"={P['nop']}", GREEN),
            "earn": (f"={R('nop')}*({R('adj_jan')}+{R('adj_jun')})", BLACK),
            "dis": (f"={R('nop')}*({R('dis_jan')}+{R('dis_jun')})/1000", BLACK),
            "arr": (f"={par(plant, 'arr')}", GREEN),
            "gap": (f"={R('arr')}-{R('earn')}", BLACK),
            "rec": (f"={R('earn')}/{R('arr')}", BLACK),
        }[key]
        put(an, f"{col}{r}", f, font, fmt, fill=KEY_FILL if key in ("earn", "dis") else None)

wb.move_sheet("Monthly", offset=-4)
wb.move_sheet("Annual", offset=-4)
wb.calculation.fullCalcOnLoad = True
wb.save(OUT)
print("saved", OUT)
