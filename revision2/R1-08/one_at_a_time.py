"""One-at-a-time sensitivity of the verdicts: vary one bound, hold the others at the declared values."""
import pandas as pd, sys
S = pd.read_csv(sys.argv[1] + "/verdict_surface.csv.gz")
DEF = dict(delta=0.10, r_min=0.5, a_max=200, rho=0.1, pi=0.002)
rows = []
for p in DEF:
    q = S
    for o, v in DEF.items():
        if o != p:
            q = q[q[o] == v]
    for val, x in q.groupby(p):
        for vw, y in x.groupby("view"):
            c = y.verdict.value_counts()
            a = y.alert_term.value_counts()
            gn = y.generalization.value_counts()
            rows.append(dict(param=p, value=val, view=vw,
                             pass_=c.get("pass", 0), inconcl=c.get("inconclusive", 0), fail=c.get("fail", 0),
                             gen=f"{gn.get('pass',0)}/{gn.get('inconclusive',0)}/{gn.get('fail',0)}",
                             alert=f"{a.get('pass',0)}/{a.get('inconclusive',0)}/{a.get('fail',0)}"))
T = pd.DataFrame(rows)
T.to_csv(sys.argv[1] + "/one_at_a_time.csv", index=False)
print(T.to_string(index=False))
# full grid
print("\nFULL GRID per view: verdict counts over all", S.groupby("view").size().iloc[0] // 6, "bound combinations x 6 models")
print(S.groupby("view").verdict.value_counts().unstack(fill_value=0).to_string())
print("grid sizes:", {c: sorted(S[c].unique().tolist()) for c in ["delta", "r_min", "a_max", "rho", "pi"]})
