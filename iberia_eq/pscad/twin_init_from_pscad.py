r"""PSCAD r 0 state for the RMS twin start (RUNLOG S34 sec 19, agent claude-main).

usage: python iberia_eq/pscad/twin_init_from_pscad.py <B1> [<B2> <C>] --works <build> [<build> <build>] --at 12.0 --out twin_s34/init_<tag>.json
Writes {units: {"P0/Sbase": [P MW, Q Mvar]}, tie: [P, Q], f: Hz} at --at (mean over 0.2 s before it). Units are keyed by P0 and Sbase
(the twin matches them to its case units the same way). The SyncUnit map: the last record's build (v2.map order = Main.f call order),
earlier records by state continuity at the snapshot handover (q_hold_check.py method). Use the twin with
`rms_replay.py --init-json <file> --src xd2`: each unit starts at the PSCAD P / Q, CE takes the PSCAD tie flow.
"""
import argparse, json, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from scipy.optimize import linear_sum_assignment
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"); WK = os.environ.get("PSCAD_WORK", r"C:\PSCAD_work\claude-main")
ap = argparse.ArgumentParser(); ap.add_argument("recs", nargs="+"); ap.add_argument("--works", nargs="+", required=True)
ap.add_argument("--at", type=float, default=12.0); ap.add_argument("--out", required=True); A = ap.parse_args()
ALT = [r"C:\PSCAD_work\claude-mac\v2_runs"]                      # records kept in the other agent's root (e.g. v25ra)
def bdir(w): return os.path.join(w if os.path.isabs(w) else os.path.join(WK, w), "v2.gf81_x86")
def umap(w):
    bf = bdir(w); order = []
    for x in re.findall(r'Path="Main.0..(SyncUnit.\d+.):', open(os.path.join(bf, "v2.map"), encoding="latin-1").read()):
        if x not in order: order.append(x)
    fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read())
    cl = [[v.strip() for v in a.split(",")] for a in re.findall(r"CALL SyncUnitDyn.(?:[A-Za-z]\w*, *)?(.*?).\s*\n", fs, flags=re.S)][:len(order)]
    return {u: (float(v[5]), float(v[0]), float(v[8])) for u, v in zip(order, cl)}   # P0, Sbase, Ph0
def rec(r, w):
    for root in [RUNS] + ALT:
        fo = os.path.join(root, r)
        if os.path.exists(os.path.join(fo, "v2.infx")) and any(f.endswith(".out") for f in os.listdir(fo)): return load(fo, "v2")
    return load(bdir(w), "v2")
parts = [[*rec(r, w), umap(w)] for r, w in zip(A.recs, A.works)]
Q4 = ("POUT", "QOUT", "DVR", "TMECH")
def state(t, c, u, te, side):
    n = min(len(t), *(len(c[f"{u}:{q}"]) for q in Q4))
    m = (t[:n] > te - 0.05) & (t[:n] <= te) if side < 0 else (t[:n] >= te) & (t[:n] < te + 0.05)
    return np.array([np.mean(np.asarray(c[f"{u}:{q}"][:n])[m]) for q in Q4])
for k in range(len(parts) - 2, -1, -1):
    (t0, c0, _), (t1, c1, m1) = parts[k], parts[k + 1]; te = t1[0] + 0.01
    u0 = sorted({x.split(":")[0] for x in c0 if "SyncUnit(" in x}); u1 = list(m1)
    cost = np.array([[np.abs(state(t0, c0, a, te, -1) - state(t1, c1, b, te, +1)).sum() for b in u1] for a in u0])
    ri, ci = linear_sum_assignment(cost); parts[k][2] = {u0[i]: m1[u1[j]] for i, j in zip(ri, ci)}
    print(f"{A.recs[k]}: map by continuity, max mismatch {cost[ri, ci].max():.4f}")
t, c, m_ = parts[0]; n = len(t); w = (t > A.at - 0.2) & (t <= A.at)
mean = lambda k: float(np.mean(np.asarray(c[k])[:n][w[:len(c[k])]]))
out = {"at": A.at, "rec": A.recs[0], "units": {}}
for u, (p0, sb, ph0) in m_.items():                              # key P0/Sbase/Ph0: E1 N / CYL and E3 VAL / CAT share P0 and Sbase
    out["units"][f"{p0:g}/{sb:g}/{ph0:.6f}"] = [mean(u + ":POUT") * sb, mean(u + ":QOUT") * sb]
out["tie"] = [mean("PFR"), mean("QFR")]
ws = [k for k in c if k.endswith(":Wspd")]; out["f"] = float(np.mean([mean(k) for k in ws]) / (2 * np.pi))
json.dump(out, open(os.path.join(HERE, A.out), "w"), indent=1)
print(f"written {A.out}: tie {out['tie'][0]:.0f} MW / {out['tie'][1]:.0f} Mvar, f {out['f']:.4f} Hz, {len(out['units'])} units")
for k_, (p, q) in sorted(out["units"].items(), key=lambda x: -abs(float(x[0].split('/')[0]))): print(f"  P0 {k_:>14s}: {p:8.1f} MW {q:7.1f} Mvar")
