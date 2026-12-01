#!/usr/bin/env python3
"""R2-02 / R2-04: the reference statistics of the paper (revision_stats_r1.references_section)
recomputed with the matched-size references of EXP-076 in place of EXP-068.

Only the input experiment changes; the code path is the paper's. The NB ratio of the
random-split reference is changed from 60,000/240,000 = 0.25 to the mean of
60,000/n_train over the 20 matched units (the test set is unchanged, the training set
is smaller). Writes processed/references.csv and processed/reference_vs_transfer.csv
to <outdir>, and the same files for EXP-068 (unchanged code) for a side-by-side check.

Usage: python reference_stats_matched.py <repo_r1> <outdir>
"""
import sys
from pathlib import Path

import pandas as pd

REPO, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
sys.path.insert(0, str(REPO / "analysis"))
sys.path.insert(0, str(REPO / "src"))
import revision_stats_r1 as R  # noqa: E402

orig_load = R.load_reference


def run(exp: str, tag: str, ratio_random: float):
    def load_reference(design, labels):
        runs, gcs = [], []
        for d in sorted((R.RES / exp).glob(f"{design}__{labels}*")):
            if (d / "raw/runs.csv").exists():
                runs.append(pd.read_csv(d / "raw/runs.csv"))
            if (d / "raw/tau_counts_by_group.csv").exists():
                gcs.append(pd.read_csv(d / "raw/tau_counts_by_group.csv"))
        if not runs:
            return None, None
        return (pd.concat(runs).drop_duplicates(["unit", "model", "view"]),
                pd.concat(gcs) if gcs else None)
    R.load_reference = load_reference
    orig_nb = R.C.nb_ci

    def nb_ci(d, ratio):                     # only the random-split call passes 0.25
        return orig_nb(d, ratio_random if ratio == 0.25 else ratio)
    R.C.nb_ci = nb_ci
    R.OUT = OUT / tag
    (R.OUT / "processed").mkdir(parents=True, exist_ok=True)
    R.references_section(R.C.N_BOOT)
    R.C.nb_ci = orig_nb


r = pd.read_csv(next((R.RES / "EXP-076").glob("random__clean*")) / "raw/runs.csv") \
    if list((R.RES / "EXP-076").glob("random__clean*")) else None
ratio = float((60_000 / r.drop_duplicates("unit").n_train).mean()) if r is not None else 0.25
print("random-split NB ratio (matched):", round(ratio, 4))
run("EXP-068", "EXP-068_240k", 0.25)
run("EXP-076", "EXP-076_matched", ratio)
a = pd.read_csv(OUT / "EXP-068_240k/processed/reference_vs_transfer.csv")
b = pd.read_csv(OUT / "EXP-076_matched/processed/reference_vs_transfer.csv")
ship = pd.read_csv(R.RES / "EXP-075/processed/reference_vs_transfer.csv")
pd.testing.assert_frame_equal(a[["model", "view", "point", "lo", "hi"]].reset_index(drop=True),
                              ship[["model", "view", "point", "lo", "hi"]].reset_index(drop=True))
print("EXP-068 recomputation equals the shipped reference_vs_transfer.csv")
m = a.merge(b, on=["model", "view"], suffixes=("_240k", "_matched"))
cols = ["model", "view", "ref_ba_240k", "ref_ba_matched", "transfer_ba_matched", "point_240k",
        "point_matched", "lo_matched", "hi_matched", "p_holm_240k", "p_holm_matched"]
print(m[cols].round(4).to_string(index=False))
m.to_csv(OUT / "reference_vs_transfer_240k_vs_matched.csv", index=False)
ra = pd.read_csv(OUT / "EXP-068_240k/processed/references.csv")
rb = pd.read_csv(OUT / "EXP-076_matched/processed/references.csv")
mm = ra.merge(rb, on=["design", "labels", "view", "model"], suffixes=("_240k", "_matched"))
print(mm[["design", "labels", "view", "model", "ba_240k", "ba_matched", "lo_matched", "hi_matched"]]
      .round(4).to_string(index=False))
mm.to_csv(OUT / "references_240k_vs_matched.csv", index=False)
