"""R2-04: rerun the paper's generator (analysis/make_assets_r1.py) with the matched
references of EXP-076, writing macros and tables to <out>, and diff the macros and
the transfer table against those of the shipped generator run (EXP-068 references)."""
import shutil, sys, re
from pathlib import Path
import pandas as pd
REPO, E, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve()
sys.path.insert(0, str(REPO / "analysis")); sys.path.insert(0, str(REPO / "src"))
import make_assets_r1 as MA

def run(tag, refdir):
    P = OUT / tag / "processed"
    if P.exists(): shutil.rmtree(P)
    shutil.copytree(REPO / "results/EXP-075/processed", P)
    if refdir is not None:
        for f in ("references.csv", "reference_vs_transfer.csv"):
            shutil.copy(refdir / "processed" / f, P / f)
    MA.P = P; MA.PAPER = OUT / tag / "paper"; MA.TAB = MA.PAPER / "tables"; MA.FIG = MA.PAPER / "figs"
    MA.MACROS.clear()
    (MA.PAPER).mkdir(parents=True, exist_ok=True); MA.TAB.mkdir(exist_ok=True); MA.FIG.mkdir(exist_ok=True)
    src_pre = REPO / "paper/r1/_preamble_from_submission.tex"
    if src_pre.exists(): shutil.copy(src_pre, MA.PAPER / "_preamble_from_submission.tex")
    MA.style(); MA.numbers(); MA.table_transfer()
    B = chr(92)
    pat = B + B + "newcommand" + B + "{" + B + B + r"(\w+)" + B + "}" + B + "{(.*)" + B + "}"
    return dict(re.findall(pat, (MA.PAPER / "numbers_r1.tex").read_text(encoding="utf-8")))

a = run("shipped_refs", None)
b = run("matched_refs", E / "R2-02/EXP-076_matched")
diff = {k: (a.get(k), b.get(k)) for k in set(a) | set(b) if a.get(k) != b.get(k)}
print("macros:", len(a), "changed:", len(diff))
for k, v in sorted(diff.items()): print(" ", k, v)
ta = (OUT / "shipped_refs/paper/tables/transfer.tex").read_text().splitlines()
tb = (OUT / "matched_refs/paper/tables/transfer.tex").read_text().splitlines()
print("transfer.tex changed rows:")
for x, y in zip(ta, tb):
    if x != y: print("  -", x); print("  +", y)
