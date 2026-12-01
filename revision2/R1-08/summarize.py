import pandas as pd, sys
S = pd.read_csv(sys.argv[1] + "/verdict_surface.csv.gz")
loose = S[(S.a_max == 10000) & (S.rho == 0.01) & (S.pi == 0.05) & (S.delta == 0.4)]
cols = ["model", "r_min", "recall", "recall_lo", "recall_hi", "recall_outcome", "alerts", "alerts_lo", "alerts_hi",
        "alerts_outcome", "ppv_lo", "ppv_outcome", "alert_term", "generalization", "verdict"]
for vw in ["clean", "relab", "all"]:
    print("==", vw, "(loosest bounds: A_max 10000, rho 0.01, pi 0.05, delta 0.40)")
    print(loose[loose.view == vw][cols].round(3).to_string(index=False))
# which condition blocks the alert term across the whole grid
S["blk_recall"] = S.recall_outcome != "pass"
S["blk_alerts"] = S.alerts_outcome != "pass"
S["blk_ppv"] = S.ppv_outcome != "pass"
print("\nshare of grid cells where each alert condition is not passed, by view:")
print(S.groupby("view")[["blk_recall", "blk_alerts", "blk_ppv"]].mean().round(3).to_string())
print("\nrecall condition passes anywhere?", (S.recall_outcome == "pass").sum())
x = S[S.recall_outcome == "pass"].groupby(["view", "model", "r_min"]).size()
print(x.to_string())
