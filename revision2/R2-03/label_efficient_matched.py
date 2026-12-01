#!/usr/bin/env python3
"""R2-03 / R2-05: label-efficient arm against plain transfer on IDENTICAL held-out flows,
with uncertainty over draws.

In the revision-1 Fig. 5, k = 0 was the plain transfer of EXP-064 scored on ALL 5G-NIDD
flows, while k >= 1 was scored on the capture files not drawn. Here, for every draw
(k, r) the k = 0 baseline is the EXP-064 model of the same split seed (101 + r) scored on
exactly the capture files that draw held out, from the stored per-capture-file confusion
counts. Both use the same threshold grid (the 23-value grid of EXP-069) and the same
threshold rules: 0.5 for balanced accuracy, and for the alert numbers the largest grid
threshold whose recall on the split's held-out SOURCE fold is at least r_min = 0.5.

The number of evaluated flows of the baseline is asserted equal to that of the
label-efficient run for every draw and view (identical flows).

Uncertainty: 4 draws per k. Mean and 95% t-interval over draws (3 df) for the BA of
source+k, for the paired gain over the baseline on the same flows, and min-max of the
false alerts per hour. With 4 draws these intervals are wide and are reported as such.

Usage: python label_efficient_matched.py <repo_r1> <outdir>
"""
import ast
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

REPO, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
sys.path.insert(0, str(REPO / "analysis"))
import r1_stats_core as C  # noqa: E402

RES = REPO / "results"
LE = sorted((RES / "EXP-069").glob("label_efficient__shard*"))
runs = pd.concat(pd.read_csv(d / "raw/runs.csv") for d in LE)
tc = pd.concat(pd.read_csv(d / "raw/tau_counts.csv") for d in LE)
tg = pd.concat(pd.read_csv(d / "raw/tau_counts_by_group.csv") for d in LE)
draws = pd.concat(pd.read_csv(d / "raw/draws.csv") for d in LE)
draws["drawn"] = draws.drawn.map(ast.literal_eval)
G = pd.read_parquet(RES / "EXP-064/consolidated__a_to_b_bz_c__shared/tau_counts_by_group.parquet")
GRID = np.sort(tc.tau.unique())
assert np.all(np.isin(np.round(GRID, 6), np.round(G.tau.unique(), 6))), "grids differ"
G = G[np.isin(np.round(G.tau, 6), np.round(GRID, 6))]
MODELS = ["logreg", "tree", "rf", "xgboost", "hgb", "mlp"]
LAB = dict(logreg="LR", tree="DT", rf="RF", xgboost="XGB", hgb="HGB", mlp="MLP")


def at(df, tau):
    r = df.iloc[int(np.argmin(np.abs(df.tau.to_numpy() - tau)))]
    return r[["tp", "fp", "fn", "tn"]].to_numpy(float)


def src_tau(df):
    df = df.sort_values("tau")
    rec = df.tp / (df.tp + df.fn)
    ok = df.tau[rec >= C.R_MIN]
    return float(ok.max()) if len(ok) else 0.5


rows = []
for _, d in draws.iterrows():
    k, r, seed = int(d.k), int(d.draw), int(d.split_seed)
    held = sorted(set(range(1, 21)) - set(d.drawn))
    for m in MODELS:
        # baseline: EXP-064, same split seed, same held-out files
        g0s = G[(G.model == m) & (G.split_seed == seed) & (G.domain == "source_heldout")]
        s0 = g0s.groupby("tau")[["tp", "fp", "fn", "tn"]].sum().reset_index()
        t0 = src_tau(s0)
        for view, dom in (("relab", "target_relab"), ("clean", "target_clean")):
            g0 = G[(G.model == m) & (G.split_seed == seed) & (G.domain == "b") & (G.view == view)]
            g0 = g0[C.base_cluster(g0.group).astype(int).isin(held)]
            b0 = g0.groupby("tau")[["tp", "fp", "fn", "tn"]].sum().reset_index()
            for variant in ("source+k", "target-only"):
                rk = runs[(runs.k == k) & (runs.draw == r) & (runs.variant == variant)
                          & (runs.model == m) & (runs.domain == dom)]
                if rk.empty:
                    continue
                rk = rk.iloc[0]
                c0 = at(b0, 0.5)
                assert int(c0.sum()) == int(rk.n_eval), (k, r, m, view, c0.sum(), rk.n_eval)
                sk = tc[(tc.k == k) & (tc.draw == r) & (tc.variant == variant) & (tc.model == m)]
                tk = src_tau(sk[sk.domain == "source_heldout"]) if variant == "source+k" else 0.5
                ck = at(sk[sk.domain == dom].sort_values("tau"), tk)
                cb = at(b0, t0)
                rr_k, rr_0 = C.rates(ck), C.rates(cb)
                rows.append(dict(k=k, draw=r, split_seed=seed, variant=variant, model=LAB[m], view=view,
                                 n_eval=int(rk.n_eval), held_files=len(held),
                                 ba_k=float(rk.balanced_accuracy), ba_0=float(C.ba(c0)),
                                 gain=float(rk.balanced_accuracy - C.ba(c0)),
                                 alerts_k=float(rr_k["alerts_per_h"]), recall_k=float(rr_k["recall"]),
                                 ppv_k=float(rr_k["ppv"]),
                                 alerts_0=float(rr_0["alerts_per_h"]), recall_0=float(rr_0["recall"]),
                                 ppv_0=float(rr_0["ppv"]),
                                 meet_k=bool(rr_k["recall"] >= C.R_MIN and rr_k["alerts_per_h"] <= C.A_MAX
                                             and rr_k["ppv"] >= C.RHO),
                                 meet_0=bool(rr_0["recall"] >= C.R_MIN and rr_0["alerts_per_h"] <= C.A_MAX
                                             and rr_0["ppv"] >= C.RHO)))
P = pd.DataFrame(rows)
OUT.mkdir(parents=True, exist_ok=True)
P.to_csv(OUT / "label_efficient_per_draw.csv", index=False)
print("rows", len(P), "- n_eval of baseline equals label-efficient run in every draw/view/model")


def tci(x):
    x = np.asarray(x, float)
    m = x.mean()
    if len(x) < 2 or x.std(ddof=1) == 0:
        return m, m, m
    h = stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))
    return m, m - h, m + h


S = []
for (variant, view, m, k), x in P.groupby(["variant", "view", "model", "k"]):
    bk, bklo, bkhi = tci(x.ba_k)
    b0, b0lo, b0hi = tci(x.ba_0)
    gn, gnlo, gnhi = tci(x.gain)
    S.append(dict(variant=variant, view=view, model=m, k=k, draws=len(x),
                  ba_k=bk, ba_k_lo=bklo, ba_k_hi=bkhi, ba_k_min=x.ba_k.min(), ba_k_max=x.ba_k.max(),
                  ba_0=b0, ba_0_lo=b0lo, ba_0_hi=b0hi, ba_0_min=x.ba_0.min(), ba_0_max=x.ba_0.max(),
                  gain=gn, gain_lo=gnlo, gain_hi=gnhi, gain_pos=int((x.gain > 0).sum()),
                  alerts_k=x.alerts_k.mean(), alerts_k_min=x.alerts_k.min(), alerts_k_max=x.alerts_k.max(),
                  recall_k=x.recall_k.mean(), alerts_0=x.alerts_0.mean(), alerts_0_min=x.alerts_0.min(),
                  alerts_0_max=x.alerts_0.max(), meet_k=int(x.meet_k.sum()), meet_0=int(x.meet_0.sum())))
S = pd.DataFrame(S)
S.to_csv(OUT / "label_efficient_matched_summary.csv", index=False)
pd.set_option("display.width", 250)
cols = ["model", "k", "ba_0", "ba_k", "ba_k_lo", "ba_k_hi", "gain", "gain_lo", "gain_hi", "gain_pos",
        "alerts_0", "alerts_k", "alerts_k_min", "alerts_k_max", "meet_0", "meet_k"]
for variant in ("source+k", "target-only"):
    for view in ("relab", "clean"):
        print(f"\n== {variant} / {view}")
        print(S[(S.variant == variant) & (S.view == view)][cols].round(3).to_string(index=False))


# ---- R1-04b: the three adaptation methods on the same held-out files as each draw
ARMS = {"IW": "EXP-069/consolidated__a_to_b__shared__iw",
        "CORAL": "EXP-066/consolidated__a_to_b__shared__coral",
        "DANN": "EXP-069/consolidated__a_to_b__shared__dann"}
A = []
for arm, path in ARMS.items():
    GA = pd.read_parquet(RES / path / "tau_counts_by_group.parquet")
    GA = GA[(GA.domain == "b") & np.isclose(GA.tau, 0.5)]
    for _, d in draws.iterrows():
        k, r, seed = int(d.k), int(d.draw), int(d.split_seed)
        held = sorted(set(range(1, 21)) - set(d.drawn))
        for (m, view), x in GA[GA.split_seed == seed].groupby(["model", "view"]):
            if view not in ("relab", "clean"):
                continue
            x = x[C.base_cluster(x.group).astype(int).isin(held)]
            c = x[["tp", "fp", "fn", "tn"]].sum().to_numpy(float)
            ref = P[(P.k == k) & (P.draw == r) & (P.view == view) & (P.variant == "source+k")]
            assert int(c.sum()) == int(ref.n_eval.iloc[0]), (arm, k, r, view)
            A.append(dict(arm=arm, model=LAB.get(m, m.upper()), k=k, draw=r, view=view, ba=float(C.ba(c))))
A = pd.DataFrame(A)
A.to_csv(OUT / "adaptation_on_draw_files.csv", index=False)
# per arm, view: best (max over models) mean BA on the k=1 draws' files vs source+1 and baseline
cmp_rows = []
for view in ("relab", "clean"):
    for k in (1, 2, 4, 8):
        a = A[(A.k == k) & (A.view == view)].groupby(["arm", "model"]).ba.mean()
        s = P[(P.k == k) & (P.view == view) & (P.variant == "source+k")].groupby("model")[["ba_k", "ba_0"]].mean()
        for arm in ARMS:
            for m, v in a.loc[arm].items():
                cmp_rows.append(dict(view=view, k=k, arm=arm, model=m, ba_arm=v,
                                     ba_source_k=s.ba_k.get(m, np.nan), ba_plain=s.ba_0.get(m, np.nan)))
CM = pd.DataFrame(cmp_rows)
CM.to_csv(OUT / "adaptation_vs_label_efficient.csv", index=False)
print("\n== adaptation (no target labels) vs source+k on the same held-out files, mean over 4 draws, relab, k=1")
x = CM[(CM.view == "relab") & (CM.k == 1)]
print(x.round(3).to_string(index=False))
print("\nbest adaptation BA (any arm/model) per k and view:",
      CM.groupby(["view", "k"]).ba_arm.max().round(3).to_dict())
print("source+k nonlinear range per k and view:",
      CM[CM.model != "LR"].groupby(["view", "k"]).ba_source_k.agg(["min", "max"]).round(3).to_dict())
