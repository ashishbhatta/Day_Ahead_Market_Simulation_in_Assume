"""Compare a re-run market_orders.csv against a reference run (storage revenue + per-block MCP)."""
import sys
import pandas as pd

def kpis(path, unit="Storage Nepal"):
    d = pd.read_csv(path, low_memory=False)
    s = d[d.unit_id == unit]
    rev = (s.accepted_price * s.accepted_volume * 0.25).sum() * 1.6 / 1e6
    mcp = d.groupby("start_time").accepted_price.max()
    sto = s.set_index("start_time")[["price", "volume", "accepted_volume"]]
    return rev, mcp, sto, len(d)

ref, new = sys.argv[1], sys.argv[2]
r_rev, r_mcp, r_sto, r_n = kpis(ref)
n_rev, n_mcp, n_sto, n_n = kpis(new)
print(f"rows: ref={r_n} new={n_n}")
print(f"PSH revenue (M NPR): ref={r_rev:.2f} new={n_rev:.2f}")
j = pd.concat([r_mcp.rename("ref"), n_mcp.rename("new")], axis=1)
print(f"MCP blocks: ref={r_mcp.size} new={n_mcp.size} common={j.dropna().shape[0]}")
diff = (j.ref - j.new).abs()
print(f"MCP identical blocks: {(diff < 1e-6).sum()} / {diff.notna().sum()}, max abs diff={diff.max():.2f}")
js = r_sto.join(n_sto, lsuffix="_ref", rsuffix="_new", how="outer")
for c in ["price", "volume", "accepted_volume"]:
    dd = (js[c + "_ref"] - js[c + "_new"]).abs()
    print(f"storage {c}: identical {(dd < 1e-6).sum()} / {len(js)}, max diff={dd.max():.3f}")
