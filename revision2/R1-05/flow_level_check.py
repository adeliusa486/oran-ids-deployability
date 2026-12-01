#!/usr/bin/env python3
"""R1-05 (flow level): does the per-packet byte correction leave any flow with fewer
bytes per packet than an IP header allows, in every flow of 5G-NIDD (Argus, all 20
capture files) and of the 5G core testbed (NFStream, all three files)?

After the correction a byte column must hold IP-layer bytes, so bytes/packet in each
direction must be at least the smallest IPv4 packet of the protocol (TCP 40, UDP 28,
ICMP 28 bytes, as Zeek counts on D_A). A value below the minimum means the correction
removed too much; a minimum above it would point to bytes left in (e.g. a VLAN tag).

Usage: python flow_level_check.py <repo_r1> <outdir>
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
sys.path.insert(0, str(REPO / "src"))
import os
os.chdir(REPO)
from oran_ids.data import d_b_capture_files  # noqa: E402
from oran_ids.features.shared import ARGUS_LINK_BYTES, ETH_BYTES  # noqa: E402
from oran_ids.features import shared as SH  # noqa: E402

IPMIN = {"tcp": 40, "udp": 28, "icmp": 28}
res = {"argus_link_bytes": int(ARGUS_LINK_BYTES), "eth_bytes": int(ETH_BYTES),
       "gtpu_overhead": int(SH.GTPU_OVERHEAD)}

# ---- D_B: Argus, all flows, per capture file
b = pd.read_csv(REPO / "data/raw/d_b/Combined.csv", low_memory=False)
f = d_b_capture_files(b["Offset"].to_numpy())
b["file"] = np.asarray(f)
rows = []
for d, (B, P) in {"src": ("SrcBytes", "SrcPkts"), "dst": ("DstBytes", "DstPkts")}.items():
    x = b[(b[P] > 0) & b.Proto.str.lower().isin(IPMIN)].copy()
    x["proto"] = x.Proto.str.lower()
    x["bpp_raw"] = x[B] / x[P]
    x["bpp"] = x.bpp_raw - ARGUS_LINK_BYTES
    for (fl, pr), g in x.groupby(["file", "proto"]):
        rows.append(dict(corpus="D_B", direction=d, file=int(fl), proto=pr, flows=len(g),
                         min_raw=g.bpp_raw.min(), min_corrected=g.bpp.min(),
                         below_ip_min=int((g.bpp < IPMIN[pr] - 1e-9).sum()),
                         at_ip_min_share=float((np.isclose(g.bpp, IPMIN[pr])).mean())))
DB = pd.DataFrame(rows)
res["d_b_files"] = int(DB.file.nunique())
res["d_b_flows_checked"] = int(b[(b.SrcPkts > 0)].shape[0])
res["d_b_below_ip_min"] = int(DB.below_ip_min.sum())
res["d_b_min_corrected_by_proto"] = DB.groupby("proto").min_corrected.min().to_dict()
res["d_b_files_where_min_equals_ip_min"] = {
    p: int((g.groupby("file").min_corrected.min() == IPMIN[p]).sum()) for p, g in DB.groupby("proto")}
res["d_b_files_with_proto"] = {p: int(g.file.nunique()) for p, g in DB.groupby("proto")}

# ---- D_C: NFStream, all flows, tunneled vs not
frames = []
for name in ("004-syn-flood.csv", "005-icmp-flood.csv", "003a-pfcp.csv"):
    df = pd.read_csv(REPO / "data/raw/d_c" / name, low_memory=False)
    df["file"] = name
    frames.append(df)
c = pd.concat(frames, ignore_index=True)
num = lambda s: pd.to_numeric(s, errors="coerce").fillna(0)
c["tun"] = num(c.tunnel_id) != 0
pmap = {6: "tcp", 17: "udp", 1: "icmp"}
c["proto"] = num(c.protocol).astype(int).map(pmap)
rows = []
for d, (B, P) in {"src": ("src2dst_bytes", "src2dst_packets"), "dst": ("dst2src_bytes", "dst2src_packets")}.items():
    x = c[(num(c[P]) > 0) & c.proto.notna()].copy()
    per = ETH_BYTES + np.where(x.tun, SH.GTPU_OVERHEAD, 0)
    x["bpp_raw"] = num(x[B]) / num(x[P])
    x["bpp"] = x.bpp_raw - per
    for (fl, pr, tn), g in x.groupby(["file", "proto", "tun"]):
        rows.append(dict(corpus="D_C", direction=d, file=fl, proto=pr, tunneled=bool(tn), flows=len(g),
                         min_raw=g.bpp_raw.min(), min_corrected=g.bpp.min(),
                         below_ip_min=int((g.bpp < IPMIN[pr] - 1e-9).sum()),
                         at_ip_min_share=float(np.isclose(g.bpp, IPMIN[pr]).mean())))
DC = pd.DataFrame(rows)
res["d_c_flows"] = int(len(c))
res["d_c_tunneled_flows"] = int(c.tun.sum())
res["d_c_below_ip_min"] = int(DC.below_ip_min.sum())
for col in ("min_corrected", "min_raw"):
    m = DC.groupby(["proto", "tunneled"])[col].min()
    res[f"d_c_{col}"] = {f"{p}_tun{int(t)}": float(v) for (p, t), v in m.items()}
res["d_c_flows_by_proto_tunnel"] = {f"{p}_tun{int(t)}": int(v) for (p, t), v in
                                    DC[DC.direction == "src"].groupby(["proto", "tunneled"]).flows.sum().items()}
OUT.mkdir(parents=True, exist_ok=True)
pd.concat([DB, DC]).to_csv(OUT / "flow_level_minima.csv", index=False)
(OUT / "flow_level_check.json").write_text(json.dumps(res, indent=2, default=float))
print(json.dumps(res, indent=2, default=float))
