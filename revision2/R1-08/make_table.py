"""LaTeX table of the one-at-a-time sensitivity (tab:surface) from one_at_a_time.csv."""
import sys
import pandas as pd
T = pd.read_csv(sys.argv[1] + "/one_at_a_time.csv")
T["v"] = T.apply(lambda r: f"{r.pass_}/{r.inconcl}/{r.fail}", axis=1)
NAMES = dict(delta=r"$\delta$", r_min=r"$r_{\min}$", a_max=r"$A_{\max}$ (alerts/h)", rho=r"$\rho$", pi=r"$\pi$")
DEF = dict(delta=0.10, r_min=0.5, a_max=200, rho=0.1, pi=0.002)
fmt = dict(delta=lambda x: f"{x:.2f}", r_min=lambda x: f"{x:.1f}", a_max=lambda x: f"{int(x):,}".replace(",", "{,}"),
           rho=lambda x: f"{x:g}", pi=lambda x: f"{x:g}")
lines = []
for p in ["delta", "r_min", "a_max", "rho", "pi"]:
    x = T[T.param == p].pivot(index="value", columns="view", values="v")
    g = T[(T.param == p) & (T.view == "clean")].set_index("value").gen
    a = T[(T.param == p) & (T.view == "clean")].set_index("value").alert
    vals = list(x.index)
    # collapse runs of identical rows
    groups, cur = [], [vals[0]]
    for v in vals[1:]:
        same = (x.loc[v] == x.loc[cur[-1]]).all() and g[v] == g[cur[-1]] and a[v] == a[cur[-1]]
        if same:
            cur.append(v)
        else:
            groups.append(cur); cur = [v]
    groups.append(cur)
    first = True
    for grp in groups:
        lab = fmt[p](grp[0]) if len(grp) == 1 else f"{fmt[p](grp[0])} to {fmt[p](grp[-1])}"
        if DEF[p] in grp:
            lab += r"$^{\dagger}$"
        r = grp[0]
        lines.append(f"{NAMES[p] if first else ''} & {lab} & {x.loc[r, 'all']} & {x.loc[r, 'clean']} & "
                     f"{x.loc[r, 'relab']} & {g[r]} & {a[r]} \\\\")
        first = False
    lines.append(r"\midrule")
lines = lines[:-1]
tex = "\n".join([r"\begin{tabular}{llccccc}", r"\toprule",
                 r" & & \multicolumn{3}{c}{Verdict (pass/inconcl./fail)} & \multicolumn{2}{c}{Clean, by term} \\",
                 r"\cmidrule(lr){3-5}\cmidrule(lr){6-7}",
                 r"Bound & Values & All & Clean & Relab. & Gen. & Alert \\", r"\midrule", *lines,
                 r"\bottomrule", r"\end{tabular}"])
open(sys.argv[1] + "/tab_surface.tex", "w").write(tex + "\n")
print(tex)
