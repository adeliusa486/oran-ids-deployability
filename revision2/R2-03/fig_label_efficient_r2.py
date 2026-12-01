#!/usr/bin/env python3
"""R2-03 / R2-05: Fig. 5 redrawn. Baseline (plain transfer, k = 0) and label-efficient arm
on IDENTICAL held-out capture files, with uncertainty over the four draws per k.

Reads label_efficient_per_draw.csv and label_efficient_matched_summary.csv written by
label_efficient_matched.py. Style: the paper's (analysis/make_assets_r1.py).

Usage: python fig_label_efficient_r2.py <indir> <out.pdf>
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

IN, OUTF = Path(sys.argv[1]), Path(sys.argv[2])
plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Helvetica", "Liberation Sans", "DejaVu Sans"],
    "mathtext.fontset": "stixsans", "font.size": 8, "axes.labelsize": 8,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 6.5,
    "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.6,
    "pdf.fonttype": 42, "ps.fonttype": 42})
INK, MUTE, TEAL, COR, BLUE, GRN = "#272B2E", "#8A9095", "#3C7D85", "#E2795E", "#4B7FAF", "#7FA86B"
COL = 3.45
MODELS = ["LR", "DT", "RF", "XGB", "HGB", "MLP"]
COLORS = dict(zip(MODELS, [BLUE, MUTE, GRN, TEAL, COR, INK]))
A_MAX = 200.0
S = pd.read_csv(IN / "label_efficient_matched_summary.csv")
S = S[(S.variant == "source+k") & (S.view == "relab")]
KS = [1, 2, 4, 8]
xpos = {k: i for i, k in enumerate(KS)}
dodge = dict(zip(MODELS, np.linspace(-0.27, 0.27, len(MODELS))))

fig, axes = plt.subplots(1, 3, figsize=(COL * 2.05, 2.45))
for m in MODELS:
    x = S[S.model == m].set_index("k").loc[KS]
    xs = np.array([xpos[k] for k in KS]) + dodge[m]
    c = COLORS[m]
    # (a) BA, source+k (filled, 95% t-interval over draws) and plain transfer on the same files (open)
    axes[0].errorbar(xs, x.ba_k, yerr=[x.ba_k - x.ba_k_lo, x.ba_k_hi.clip(upper=1.0) - x.ba_k],
                     fmt="o", ms=3, color=c, lw=0.8, capsize=0, label=m)
    axes[0].plot(xs, x.ba_0, ls="none", marker="o", mfc="white", mec=c, ms=3)
    # (b) paired gain over plain transfer on the same files
    axes[1].errorbar(xs, x.gain, yerr=[x.gain - x.gain_lo, x.gain_hi - x.gain], fmt="o", ms=3,
                     color=c, lw=0.8, capsize=0)
    # (c) false alerts per hour at the source-fixed threshold: mean, min-max over draws
    lo = np.maximum(x.alerts_k_min, 1.0)
    hi = np.maximum(x.alerts_k_max, 1.0)
    mid = np.maximum(x.alerts_k, 1.0)
    axes[2].errorbar(xs, mid, yerr=[mid - lo, hi - mid], fmt="o", ms=3, color=c, lw=0.8, capsize=0)
    axes[2].plot(xs, np.maximum(x.alerts_0, 1.0), ls="none", marker="o", mfc="white", mec=c, ms=3)
for ax in axes:
    ax.set_xticks(range(len(KS)), [str(k) for k in KS])
    ax.set_xlabel("Labeled 5G-NIDD files in training, $k$")
    ax.set_xlim(-0.5, len(KS) - 0.5)
axes[0].set_ylabel("BA, held-out files")
axes[0].set_ylim(0.45, 1.01)
axes[1].axhline(0, color=INK, lw=0.6, ls=":")
axes[1].set_ylabel("BA gain over plain transfer")
axes[2].set_yscale("log")
axes[2].set_ylim(0.8, 2e5)
axes[2].axhline(A_MAX, color=INK, ls=":", lw=0.8)
axes[2].text(len(KS) - 0.55, A_MAX * 1.2, r"$A_{\max}$", ha="right", fontsize=6.5)
axes[2].set_ylabel("False alerts per hour")
axes[0].plot([], [], ls="none", marker="o", mfc="white", mec=INK, ms=3, label="plain transfer ($k$ = 0), same files")
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="upper center", ncol=7, frameon=False, handletextpad=0.2, columnspacing=1.0, bbox_to_anchor=(0.5, 1.0))
for ax, t in zip(axes, ["(a)", "(b)", "(c)"]):
    ax.set_title(t, fontsize=7.5, loc="left")
fig.tight_layout(pad=0.3, rect=(0, 0, 1, 0.9))
fig.savefig(OUTF)
fig.savefig(OUTF.with_suffix(".png"), dpi=600)
print("wrote", OUTF)
