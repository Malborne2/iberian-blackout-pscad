"""Mechanical power of every synchronous unit against its design value P0 (RUNLOG sec 38).
usage: (PSCAD_RUNS set) python iberia_eq/pscad/unit_loading.py <record> --build <case folder> [--r 77]"""
import argparse, os, re, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import legacy_out; from legacy_out import load
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--build", required=True); ap.add_argument("--r", type=float, default=77); a = ap.parse_args()
if os.environ.get("RECORDS_DIR"): legacy_out.RECORDS = os.environ["RECORDS_DIR"]
B = os.path.join(a.build, "v2.gf81_x86"); fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(B, "Main.f"), encoding="latin-1").read())
cl = [[v.strip() for v in x.split(",")] for x in re.findall(r"CALL SyncUnitDyn\((.*?)\)\s*\n", fs, flags=re.S)]
order = list(dict.fromkeys(re.findall(r'Path="Main\(0\)\\(SyncUnit\(\d+\)):', open(os.path.join(B, "v2.map"), encoding="latin-1").read()))); assert len(cl) == len(order)
t, c = load(os.path.join(os.environ["PSCAD_RUNS"], a.run), "v2"); r = t - 12; k = int(np.searchsorted(r, a.r)); tot = 0; print(a.run, "at r", round(float(r[k]), 2))
for u, x in zip(order, cl):
    S, P0, q0 = float(x[1]), float(x[6]), float(x[7])
    if S >= 5000: continue
    T = c[u + ":TMECH"][k] * S; tot += T - P0; print(f"  {x[0]:6s} S {S:7.1f}  P0 {P0:7.0f}  mechanical {T:7.0f}  diff {T - P0:+6.0f}  loading {T / S:5.2f} pu   governor {c[u + ':DPGOV'][k] * S:+6.0f}   Q {c[u + ':QOUT'][k - 20:k + 20].mean() * S:6.0f} (P0 case {q0:.0f})")
print(f"  sum of differences {tot:+.0f} MW")
