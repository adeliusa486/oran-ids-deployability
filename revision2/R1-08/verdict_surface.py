#!/usr/bin/env python3
"""R1-02b / R1-07b / R1-08: verdict surface of the two-term deployability test.

Recomputes the test of Section III-C for transfer D_A -> D_B (EXP-064, 20 splits)
over a grid of bounds (delta, r_min, A_max, rho) and declared prevalences pi,
using the paper's own functions (analysis/r1_stats_core.py) on the shipped
per-split, per-capture-file confusion counts. No model is refitted.

First asserts that the default bounds reproduce results/EXP-075/processed/test__shared.csv.

Usage: python verdict_surface.py <repo_r1 path> <output dir>
"""
import itertools
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(sys.argv[1]).resolve()
OUT = Path(sys.argv[2]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(REPO / "analysis"))
import r1_stats_core as C  # noqa: E402


def _ppv_of(rec, fpr, pi=C.PI):
    """C.ppv_of with 0/0 (no detection and no false alert) defined as 0: a detector
    that raises no alert has no useful precision. Only grid corners reach this case."""
    num = pi * float(rec)
    den = num + (1 - pi) * float(fpr)
    return num / den if den > 0 else 0.0


C.ppv_of = _ppv_of

RES = REPO / "results"
D = RES / "EXP-064" / "consolidated__a_to_b_bz_c__shared"
runs = pd.read_csv(D / "runs.csv")
g = pd.read_parquet(D / "tau_counts_by_group.parquet")
raw = pd.concat(pd.read_csv(p) for p in (RES / "EXP-064").glob("a_to_b_bz_c__shared*/raw/runs.csv"))
v = raw[raw.domain == "source_heldout"].drop_duplicates("split_seed")
RATIO = float(v.n_test_groups.sum() / v.n_train_groups.sum())
MODELS = ["logreg", "tree", "rf", "xgboost", "hgb", "mlp"]
LAB = dict(logreg="LR", tree="DT", rf="RF", xgboost="XGB", hgb="HGB", mlp="MLP")
VIEWS = ["all", "clean", "relab"]

# per model/view inputs that do not depend on the bounds
inp = {}
for m in MODELS:
    gs = g[(g.model == m) & (g.domain == "source_heldout")]
    src_bt = C.counts_by_tau(gs)
    src_ba = runs[(runs.model == m) & (runs.domain == "source_heldout") & (runs.view == "all")] \
        .set_index("split_seed").balanced_accuracy
    for vw in VIEWS:
        gt = g[(g.model == m) & (g.domain == "b") & (g.view == vw)]
        r_t = runs[(runs.model == m) & (runs.domain == "b") & (runs.view == vw)].set_index("split_seed")
        d = (src_ba - r_t.balanced_accuracy).dropna()
        nb = C.nb_ci(d.to_numpy(), RATIO)
        inp[(m, vw)] = dict(src_bt=src_bt, tgt_bt=C.counts_by_tau(gt), nb=nb)


def run_test(m, vw, delta, r_min, a_max, rho, pi):
    C.R_MIN, C.A_MAX, C.RHO = r_min, a_max, rho          # module globals read at call time
    x = inp[(m, vw)]
    tau_star = C.source_thresholds(x["src_bt"], r_min)
    at = C.alert_term_nb(x["tgt_bt"], tau_star, RATIO, pi)
    gen = C.tri(x["nb"]["nb_lo"], x["nb"]["nb_hi"], delta, pass_if_below=True)
    return gen, at, C.combine(gen, at["alert_term"])


# 1. reproduce the shipped verdicts at the declared bounds
ship = pd.read_csv(RES / "EXP-075/processed/test__shared.csv")
ship = ship[ship.target == "b"].set_index(["model", "view"])
for m in MODELS:
    for vw in VIEWS:
        gen, at, ver = run_test(m, vw, 0.10, 0.5, 200.0, 0.1, 0.002)
        s = ship.loc[(m, vw)]
        assert (gen, at["alert_term"], ver) == (s.generalization, s.alert_alert_term, s.verdict), (m, vw)
        assert abs(at["alerts_per_h"] - s.alert_alerts_per_h) < 1e-6
print(f"default bounds reproduce test__shared.csv (18 cells), NB ratio {RATIO:.3f}")

# 2. the surface
DELTA = [0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40]
RMIN = [0.1, 0.3, 0.5, 0.7, 0.9]
AMAX = [20, 50, 100, 200, 500, 1000, 2000, 5000, 10000]
RHO = [0.01, 0.05, 0.1, 0.2, 0.5]
PI = [0.0005, 0.001, 0.002, 0.005, 0.01, 0.02, 0.05]
rows = []
for m, vw in itertools.product(MODELS, VIEWS):
    for r_min, pi in itertools.product(RMIN, PI):
        C.R_MIN = r_min
        x = inp[(m, vw)]
        tau_star = C.source_thresholds(x["src_bt"], r_min)
        for a_max, rho in itertools.product(AMAX, RHO):
            C.A_MAX, C.RHO = a_max, rho
            at = C.alert_term_nb(x["tgt_bt"], tau_star, RATIO, pi)
            for delta in DELTA:
                gen = C.tri(x["nb"]["nb_lo"], x["nb"]["nb_hi"], delta, pass_if_below=True)
                rows.append(dict(model=LAB[m], view=vw, delta=delta, r_min=r_min, a_max=a_max,
                                 rho=rho, pi=pi, generalization=gen,
                                 recall_outcome=at["recall_outcome"],
                                 alerts_outcome=at["alerts_outcome"], ppv_outcome=at["ppv_outcome"],
                                 alert_term=at["alert_term"], verdict=C.combine(gen, at["alert_term"]),
                                 recall=at["recall"], recall_lo=at["recall_lo"], recall_hi=at["recall_hi"],
                                 alerts=at["alerts_per_h"], alerts_lo=at["alerts_per_h_lo"],
                                 alerts_hi=at["alerts_per_h_hi"], ppv=at["ppv"], ppv_lo=at["ppv_lo"],
                                 ppv_hi=at["ppv_hi"], d_ba_lo=x["nb"]["nb_lo"], d_ba_hi=x["nb"]["nb_hi"]))
S = pd.DataFrame(rows)
S.to_csv(OUT / "verdict_surface.csv.gz", index=False)
print("grid cells:", len(S), " verdict counts:", S.verdict.value_counts().to_dict())
for vw in VIEWS:
    x = S[S.view == vw]
    print(f"[{vw}] passes:", int((x.verdict == "pass").sum()),
          " gen-pass cells:", int((x.generalization == "pass").sum()),
          " alert-pass cells:", int((x.alert_term == "pass").sum()))

# 3. compact summaries for the paper
# (a) generalization: smallest delta at which each model passes / stops failing
gsum = []
for (m, vw), x in S.groupby(["model", "view"]):
    lo, hi = x.d_ba_lo.iloc[0], x.d_ba_hi.iloc[0]
    gsum.append(dict(model=m, view=vw, d_ba_lo=lo, d_ba_hi=hi))
pd.DataFrame(gsum).to_csv(OUT / "generalization_bounds.csv", index=False)
# (b) alert term over (r_min, A_max) at rho=0.1, pi=0.002, per view: counts of outcomes
base = S[(S.rho == 0.1) & (S.pi == 0.002) & (S.delta == 0.10)]
tab = base.groupby(["view", "r_min", "a_max"]).alert_term.value_counts().unstack(fill_value=0)
tab.to_csv(OUT / "alert_term_rmin_amax.csv")
print(tab.to_string())
# (c) any combination where some detector passes the full test
P = S[S.verdict == "pass"]
P.to_csv(OUT / "passing_cells.csv", index=False)
if len(P):
    print(P.groupby(["view", "model"]).agg(n=("verdict", "size"), dmin=("delta", "min"),
                                           rmax=("r_min", "max"), amin=("a_max", "min"),
                                           rhomax=("rho", "max"), pimin=("pi", "min")).to_string())
# (d) prevalence sensitivity of operational precision at the source-fixed threshold (r_min=0.5)
pp = S[(S.r_min == 0.5) & (S.a_max == 200) & (S.rho == 0.1) & (S.delta == 0.10)][
    ["model", "view", "pi", "recall", "alerts", "ppv", "ppv_lo", "ppv_hi", "ppv_outcome"]]
pp.to_csv(OUT / "ppv_by_pi.csv", index=False)
print(pp[pp.view == "clean"].pivot(index="model", columns="pi", values="ppv").round(3).to_string())
