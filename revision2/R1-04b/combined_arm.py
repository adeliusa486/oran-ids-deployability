#!/usr/bin/env python3
"""R1-04b: summary of the combined CORAL+IW arm (EXP-077), in the views of the paper.

The runner stores per-capture-file confusion counts on the 23-value grid for every
split. Views of 5G-NIDD are derived from them exactly as in the paper: 'clean' drops
cluster '5|c' (the benign-labelled flood copies), 'relab' counts the copies as attack
(their fp become tp and their tn become fn). Balanced accuracy at tau = 0.5 per split,
mean over the 20 splits, beside the plain and the other adaptation arms of Table 5,
and on the held-out files of each label-efficient draw (k = 1), beside source+1.

Usage: python combined_arm.py <repo_r1> <outdir>
"""
import ast
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
sys.path.insert(0, str(REPO / "analysis"))
import r1_stats_core as C  # noqa: E402

RES = REPO / "results"
D = next((RES / "EXP-077").glob("a_to_b__shared__coral+iw*"))
runs = pd.read_csv(D / "raw/runs.csv")
G = pd.read_csv(D / "raw/tau_counts_by_group.csv")
G = G[np.isclose(G.tau, 0.5)]
LAB = dict(logreg="LR", tree="DT", rf="RF", xgboost="XGB", hgb="HGB", mlp="MLP")


def view_counts(g, view, keep_files=None):
    g = g.copy()
    g["cl"] = C.base_cluster(g.group).astype(int)
    if keep_files is not None:
        g = g[g.cl.isin(keep_files)]
    cp = g.group.astype(str).str.endswith("|c")
    c = g[~cp][["tp", "fp", "fn", "tn"]].sum().to_numpy(float)
    if view == "relab":
        x = g[cp][["tp", "fp", "fn", "tn"]].sum().to_numpy(float)
        c = c + np.array([x[0] + x[1], 0, x[2] + x[3], 0])
    return c


rows = []
for (m, seed), g in G[G.domain == "b"].groupby(["model", "split_seed"]):
    if m in ("majority", "stratified"):
        continue
    src = runs[(runs.model == m) & (runs.split_seed == seed) & (runs.domain == "source_heldout")]
    row = dict(model=LAB[m], split_seed=seed, src_ba=float(src.balanced_accuracy.iloc[0]))
    for view in ("clean", "relab"):
        c = view_counts(g, view)
        row[f"ba_{view}"] = float(C.ba(c))
        row[f"fpr_{view}"] = float(c[1] / (c[1] + c[3]))
    rows.append(row)
P = pd.DataFrame(rows)
assert P.split_seed.nunique() == 20, P.split_seed.nunique()
OUT.mkdir(parents=True, exist_ok=True)
P.to_csv(OUT / "combined_per_split.csv", index=False)
S = P.groupby("model")[["src_ba", "ba_clean", "fpr_clean", "ba_relab"]].mean()
arms = {a: pd.read_csv(RES / f"EXP-075/processed/arm__{a}.csv") for a in ("shared", "iw", "coral", "dann")}
cmp = S.copy()
for a, d in arms.items():
    d = d.assign(model=d.model.map(lambda k: LAB.get(k, k.upper()))).set_index("model")
    cmp[f"{a}_clean"] = d.tgt_ba_clean
print(cmp.round(3).to_string())
cmp.to_csv(OUT / "combined_vs_arms.csv")

# on the held-out files of each k = 1 draw
dr = pd.concat(pd.read_csv(d / "raw/draws.csv") for d in sorted((RES / "EXP-069").glob("label_efficient__shard*")))
dr["drawn"] = dr.drawn.map(ast.literal_eval)
le = pd.read_csv(OUT.parent / "R2-03/label_efficient_per_draw.csv")
mm = []
for _, d in dr[dr.k == 1].iterrows():
    held = sorted(set(range(1, 21)) - set(d.drawn))
    for m in LAB:
        g = G[(G.domain == "b") & (G.model == m) & (G.split_seed == d.split_seed)]
        c = view_counts(g, "relab", held)
        ref = le[(le.k == 1) & (le.draw == d.draw) & (le.view == "relab") & (le.variant == "source+k")
                 & (le.model == LAB[m])].iloc[0]
        assert int(c.sum()) == int(ref.n_eval)
        mm.append(dict(model=LAB[m], draw=d.draw, ba_combined=float(C.ba(c)), ba_source1=ref.ba_k))
MM = pd.DataFrame(mm).groupby("model").mean(numeric_only=True)
print(MM.round(3).to_string())
MM.to_csv(OUT / "combined_vs_source1_same_files.csv")
nl = ["DT", "RF", "XGB", "HGB", "MLP"]
fmt = lambda x: f"{x:.2f}"
summ = dict(RCombTreeCleanMin=fmt(S.loc[["DT", "RF", "XGB", "HGB"]].ba_clean.min()),
            RCombTreeCleanMax=fmt(S.loc[["DT", "RF", "XGB", "HGB"]].ba_clean.max()),
            RCombBestClean=fmt(S.ba_clean.max()), RCombBestModel=S.ba_clean.idxmax(),
            RCombMLPClean=fmt(S.loc["MLP"].ba_clean),
            RCombBestSameFilesOne=fmt(MM.ba_combined.max()),
            RCombFPRMin=fmt(S.fpr_clean.min()), RCombFPRMax=fmt(S.fpr_clean.max()))
dg = pd.read_csv(D / "raw/adaptation_diagnostics.csv")
summ.update(RCombDomAccMin=f"{dg.iw_domain_acc.min():.3f}", RCombDomAccMax=f"{dg.iw_domain_acc.max():.3f}",
            RCombESSmin=f"{100 * dg.iw_ess_frac.min():.0f}")
(OUT / "combined_summary.json").write_text(json.dumps(summ, indent=2))
print(json.dumps(summ, indent=2))
print("combined below plain shared (clean) for:", list(S.index[S.ba_clean < cmp.shared_clean]))
print("best combined on k=1 files below lowest nonlinear source+1:",
      MM.ba_combined.max() < MM.loc[nl].ba_source1.min())
