#!/usr/bin/env python3
"""R1-05 (packet level): the link-layer overhead of every IPv4 frame in all 20 raw
5G-NIDD captures (GTP removed, as published), not only the four of EXP-074.

For each frame: overhead = frame length - IPv4 total length. Classes:
  eth14      exactly 14 bytes: plain Ethernet header (what the correction removes)
  vlan18     18 bytes with one 802.1Q tag (Ethernet header + 4-byte tag)
  pad        larger than 14 (or 18 with a tag) on a short frame: Ethernet padding to the
             60-byte minimum, which carries no IP bytes
  other      anything else
Also counts frames that still carry a GTP-U header (UDP port 2152) after GTP removal.

Usage: python pcap_all_captures.py <pcap dir> <outdir>
"""
import json
import sys
import time
import zipfile
from collections import Counter
from pathlib import Path

import dpkt
import pandas as pd

PCAP, OUT = Path(sys.argv[1]), Path(sys.argv[2])
STATIONS = [int(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else [1, 2]
ZIPS = {1: (PCAP / "BS1_GTP_removed.zip", "BS1_GTP_removed/{}_BS1_nogtp.pcapng"),
        2: (PCAP / "BS2_GTP_removed.zip", "BS2 GTP removed/{}_BS2_nogtp.pcapng")}
NAMES = {1: ["Goldeneye", "ICMPflood", "Slowloris", "SSH", "SYNflood", "SYNScan",
             "TCPConnect", "Torshammer", "UDPflood", "UDPScan"],
         2: ["Goldeneye", "ICMPflood", "Slowloris", "SSH", "SYNflood", "SYNscan",
             "TCPConnect", "Torshammer", "UDPflood", "UDPScan"]}
rows = []
for st in STATIONS:
    zpath, pat = ZIPS[st]
    with zipfile.ZipFile(zpath) as zf:
        names = set(zf.namelist())
        for i, name in enumerate(NAMES[st]):
            member = pat.format(name)
            if member not in names:
                cand = [n for n in names if n.lower().endswith(f"{name.lower()}_bs{st}_nogtp.pcapng")]
                member = cand[0]
            t0 = time.time()
            c, links, ov = Counter(), Counter(), Counter()
            with zf.open(member) as fh:
                rd = dpkt.pcapng.Reader(fh)
                links[int(rd.datalink())] += 1
                for _ts, buf in rd:
                    c["frames"] += 1
                    try:
                        eth = dpkt.ethernet.Ethernet(buf)
                    except Exception:
                        c["undecodable"] += 1
                        continue
                    ip = eth.data
                    if not isinstance(ip, dpkt.ip.IP):
                        c["non_ipv4"] += 1
                        continue
                    c["ipv4"] += 1
                    tags = len(getattr(eth, "vlan_tags", []) or [])
                    hdr = 14 + 4 * tags
                    d = len(buf) - ip.len
                    ov[d] += 1
                    if tags:
                        c["vlan_tagged"] += 1
                    if d == 14 and tags == 0:
                        c["eth14"] += 1
                    elif d == hdr and tags == 1:
                        c["vlan18"] += 1
                    elif d > hdr and len(buf) <= 64:
                        c["pad"] += 1
                    else:
                        c["other"] += 1
                    if isinstance(ip.data, dpkt.udp.UDP) and 2152 in (ip.data.sport, ip.data.dport):
                        c["gtpu_left"] += 1
            file_no = i + 1 + 10 * (st - 1)
            rows.append(dict(file=file_no, station=st, capture=name, link_types=dict(links),
                             top_overheads=dict(ov.most_common(5)), read_s=round(time.time() - t0, 1), **c))
            print(json.dumps(rows[-1]), flush=True)
OUT.mkdir(parents=True, exist_ok=True)
D = pd.DataFrame(rows).fillna(0)
tag = "_".join(map(str, STATIONS))
D.to_csv(OUT / f"pcap_station{tag}.csv", index=False)
parts = sorted(OUT.glob("pcap_station?.csv"))
if len(STATIONS) == 1 and len(parts) < 2:
    print("station", tag, "done; run the other station to finish"); sys.exit(0)
if len(STATIONS) == 1:
    D = pd.concat(pd.read_csv(q) for q in parts).fillna(0)
D.to_csv(OUT / "pcap_all_captures.csv", index=False)
import ast
D["iplen22"] = [ast.literal_eval(t).get(-22, 0) if isinstance(t, str) else t.get(-22, 0) for t in D.top_overheads]
tot = D[["frames", "ipv4", "eth14", "vlan18", "pad", "other", "vlan_tagged", "gtpu_left", "iplen22"]].sum()
summ = dict(captures=int(len(D)), **{k: int(v) for k, v in tot.items()},
            share_eth14=float(tot.eth14 / tot.ipv4), share_vlan18=float(tot.vlan18 / tot.ipv4),
            share_pad=float(tot["pad"] / tot.ipv4), share_other=float(tot.other / tot.ipv4), share_iplen22=float(tot.iplen22 / tot.ipv4),
            per_file_share_eth14_min=float((D.eth14 / D.ipv4).min()),
            per_file_share_eth14_max=float((D.eth14 / D.ipv4).max()),
            per_file_share_vlan_max=float((D.vlan18 / D.ipv4).max()))
(OUT / "pcap_all_captures.json").write_text(json.dumps(summ, indent=2))
print(json.dumps(summ, indent=2))
