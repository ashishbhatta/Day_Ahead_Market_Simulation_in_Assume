"""Scan every market_orders* file under the project and compute storage KPIs.

Revenue (INR) = sum(accepted_price * accepted_volume * 0.25) over storage bids
(accepted_volume >0 = discharge/sell, <0 = charge/buy). NPR = INR * 1.6.
"""
import sys, os, glob, json, hashlib
import pandas as pd

root = sys.argv[1]
out = sys.argv[2]
rows = []
files = [p for p in glob.glob(os.path.join(root, "**", "*"), recursive=True)
         if os.path.isfile(p) and "market_order" in os.path.basename(p).lower().replace(" ", "_")
         and os.path.splitext(p)[1].lower() in (".csv", ".xlsx")
         and not os.path.basename(p).startswith("~$")]
for p in sorted(files):
    rel = os.path.relpath(p, root)
    r = {"file": rel}
    try:
        h = hashlib.md5(open(p, "rb").read()).hexdigest()
        r["md5"] = h
        if p.lower().endswith(".csv"):
            df = pd.read_csv(p, low_memory=False)
        else:
            xl = pd.ExcelFile(p)
            r["sheets"] = "|".join(xl.sheet_names)
            df = xl.parse(xl.sheet_names[0])
        r["nrows"] = len(df)
        r["cols"] = "|".join(map(str, df.columns))[:300]
        if "start_time" in df.columns:
            st = pd.to_datetime(df["start_time"], errors="coerce")
            r["t_min"], r["t_max"] = str(st.min()), str(st.max())
        if "simulation" in df.columns:
            r["simulation"] = "|".join(map(str, df["simulation"].dropna().unique()[:5]))
        if {"accepted_price", "accepted_volume"} <= set(df.columns):
            ap = pd.to_numeric(df["accepted_price"], errors="coerce")
            av = pd.to_numeric(df["accepted_volume"], errors="coerce")
            if "unit_id" in df.columns:
                uid = df["unit_id"].astype(str)
                units = sorted(u for u in uid.unique() if any(k in u.lower() for k in ("storage", "psh", "bess", "battery", "pump")))
                r["storage_units"] = "|".join(units)
                m = uid.isin(units)
            else:
                m = pd.Series(True, index=df.index)
                r["storage_units"] = "(no unit_id col: whole file)"
            a, v = ap[m], av[m]
            r["storage_rows"] = int(m.sum())
            r["rev_INR"] = float((a * v * 0.25).sum())
            r["rev_MNPR"] = r["rev_INR"] * 1.6 / 1e6
            r["dis_MWh"] = float((v.clip(lower=0) * 0.25).sum())
            r["ch_MWh"] = float((-v.clip(upper=0) * 0.25).sum())
            r["sell_INR"] = float((a * v.clip(lower=0) * 0.25).sum())
            r["buy_INR"] = float((a * -v.clip(upper=0) * 0.25).sum())
            # mean MCP over all accepted orders per timestamp
            if "start_time" in df.columns:
                mcp = df.assign(ap=ap).groupby("start_time")["ap"].max()
                r["mean_mcp"] = float(mcp.mean())
                r["n_blocks"] = int(mcp.size)
    except Exception as e:
        r["error"] = repr(e)[:200]
    rows.append(r)
    print(json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items() if k not in ("cols",)}), flush=True)
pd.DataFrame(rows).to_csv(out, index=False)
