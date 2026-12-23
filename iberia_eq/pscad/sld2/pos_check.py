r"""PSCAD read-back of every component position on the pages of a case (claude-sld, S36): PSCAD may move a component on load
(seen: some origins on x = 88 grid units), which disconnects its datalabels. Exit 1 if any position differs from the file.
usage: python pos_check.py <work folder with v2.pscx> [page ...]"""
import sys, os, re, time, atexit
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..")); sys.path.insert(0, HERE)
import mhi.pscad, pscx as X
from pscad_licence import ensure_licence
WORK = sys.argv[1]; c = X.Case(os.path.join(WORK, "v2.pscx"))
import classify as CL
pgs = sys.argv[2:] or ["Main"] + [m for m in CL.MODULES if f'name="{m}"' in c.T]
pscad = mhi.pscad.launch(minimize=True, splash=False, timeout=120); atexit.register(lambda: pscad.quit())
ensure_licence(pscad, lambda *m: None)
pscad.load(os.path.join(WORK, "v2.pscx")); prj = pscad.project("v2"); bad = 0
for pg in pgs:
    us, ws = c.items(pg); F = {int(u["id"]): (u["x"] // 18, u["y"] // 18, u["defn"], u["P"].get("Name", "")) for u in us}
    cv = prj.canvas(pg); n = 0; moved = []
    for comp in cv.components():
        i = comp.iid
        if i not in F: continue
        loc = comp.location; n += 1
        if (loc[0], loc[1]) != F[i][:2]: moved.append((F[i][2], F[i][3], F[i][:2], tuple(loc)))
    print(f"{pg}: {n} components read back, {len(moved)} moved by PSCAD", moved[:8], flush=True); bad += len(moved)
print("POSCHECK", "PASS" if not bad else f"FAIL ({bad})"); sys.exit(1 if bad else 0)
