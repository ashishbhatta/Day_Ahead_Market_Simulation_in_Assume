"""Search cached cell values of every .xlsx (<=12 MB) for the paper's key numbers."""
import sys, os, glob, warnings
import openpyxl
warnings.filterwarnings("ignore")
root = sys.argv[1]
targets = {
    "PSH_Jan_rev_156.03": (156.03, 0.006), "BESS_Jan_rev_144.50": (144.50, 0.006),
    "PSH_Jun_rev_119.02": (119.02, 0.006), "BESS_Jun_rev_138.91": (138.91, 0.006),
    "PSH_Jan_dis_8626": (8626, 0.6), "PSH_Jun_dis_14657": (14657, 0.6),
    "BESS_Jan_dis_10069": (10069, 0.6), "BESS_Jun_dis_11980": (11980, 0.6),
    "MAE_Jan_1656.45": (1656.45, 0.006), "MAE_Jun_1960.38": (1960.38, 0.006),
    "RMSE_Jan_1973.45": (1973.45, 0.006), "RMSE_Jun_2336.67": (2336.67, 0.006),
    "mean_actual_Jan_3864.46": (3864.46, 0.006), "mean_actual_Jun_5168.22": (5168.22, 0.006),
    "MCV_sim_Jan_7070": (7070, 0.6), "MCV_sim_Jun_7360": (7360, 0.6),
    "MCV_act_Jan_8233": (8233, 0.6), "MCV_act_Jun_5991": (5991, 0.6),
    "annual_PSH_1558.6": (1558.6, 0.06), "annual_BESS_1606": (1606.0, 0.6),
    "spread_sim_Jan_3123.21": (3123.21, 0.006), "spread_act_Jan_6739.86": (6739.86, 0.006),
    "3yr_mean_4707": (4707, 0.6), "3yr_sd_541.56": (541.56, 0.006),
    "reserve_hrs_PSH_6688.66": (6688.66, 0.006), "reserve_hrs_BESS_7087.05": (7087.05, 0.006),
    "Jan_rev_INR_97.52M": (97518750, 2000), "DSM_1792.8": (1792.8, 0.06),
}
for p in sorted(glob.glob(os.path.join(root, "**", "*.xlsx"), recursive=True)):
    if os.path.basename(p).startswith("~$") or os.path.getsize(p) > 12e6:
        continue
    try:
        wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
    except Exception as e:
        print("ERR", p, e); continue
    hits = []
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for c in row:
                v = c.value
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    for k, (t, tol) in targets.items():
                        if abs(v - t) <= tol or abs(v / 1e6 - t) <= tol:
                            hits.append(f"{k}@{ws.title}!{getattr(c,'coordinate','?')}={v}")
    if hits:
        print(os.path.relpath(p, root), "::", "; ".join(hits[:25]), flush=True)
