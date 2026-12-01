"""Summary of pcap_all_captures.py from the two per-station CSVs (no rescan)."""
import ast, json, sys
from pathlib import Path
import pandas as pd
OUT = Path(sys.argv[1])
D = pd.concat(pd.read_csv(q) for q in sorted(OUT.glob("pcap_station?.csv"))).fillna(0)
assert len(D) == 20 and sorted(D.file) == list(range(1, 21))
D["iplen22"] = [ast.literal_eval(t).get(-22, 0) for t in D.top_overheads]
D.to_csv(OUT / "pcap_all_captures.csv", index=False)
cols = ["frames", "ipv4", "eth14", "vlan18", "pad", "other", "vlan_tagged", "gtpu_left", "iplen22"]
tot = D[cols].sum()
summ = dict(captures=int(len(D)), **{k: int(tot[k]) for k in cols},
            share_eth14=float(tot["eth14"] / tot["ipv4"]), share_vlan18=float(tot["vlan18"] / tot["ipv4"]),
            share_pad=float(tot["pad"] / tot["ipv4"]), share_other=float(tot["other"] / tot["ipv4"]),
            share_iplen22=float(tot["iplen22"] / tot["ipv4"]),
            per_file_share_eth14_min=float((D.eth14 / D.ipv4).min()),
            per_file_share_eth14_max=float((D.eth14 / D.ipv4).max()),
            per_file_share_vlan_max=float((D.vlan18 / D.ipv4).max()))
(OUT / "pcap_all_captures.json").write_text(json.dumps(summ, indent=2))
print(json.dumps(summ, indent=2))
print(D[["file", "capture", "ipv4", "eth14", "vlan18", "iplen22", "pad", "gtpu_left"]].assign(
    eth_share=(D.eth14 / D.ipv4).round(4)).to_string(index=False))
