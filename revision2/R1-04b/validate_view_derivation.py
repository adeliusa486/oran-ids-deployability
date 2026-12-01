import sys, numpy as np, pandas as pd
sys.path.insert(0, "repo_r1/analysis")
import r1_stats_core as C
G = pd.read_csv("repo_r1/results/EXP-066/a_to_b__shared__coral/raw/tau_counts_by_group.csv")
G = G[(G.domain == "b") & np.isclose(G.tau, 0.5)]
ship = pd.read_csv("repo_r1/results/EXP-075/processed/arm__coral.csv").set_index("model")
for m, g in G.groupby("model"):
    if m not in ship.index: continue
    out = {}
    for view in ("clean", "relab"):
        r = []
        for s, gs in g.groupby("split_seed"):
            cp = gs.group.astype(str).str.endswith("|c")
            c = gs[~cp][["tp","fp","fn","tn"]].sum().to_numpy(float)
            if view == "relab":
                x = gs[cp][["tp","fp","fn","tn"]].sum().to_numpy(float)
                c = c + np.array([x[0]+x[1], 0, x[2]+x[3], 0])
            r.append(C.ba(c))
        out[view] = np.mean(r)
    print(m, round(out["clean"],4), round(ship.loc[m].tgt_ba_clean,4), round(out["relab"],4), round(ship.loc[m].tgt_ba_relab,4))
