r"""Q of the Q-hold units G4-G7 along a chain (RUNLOG S34 sec 17, agent claude-main): the evidence for replacing the r 76 krt switch.

usage: python iberia_eq/pscad/q_hold_check.py <rec1> [<rec2> ...] --works <build1> [<build2> ...] --at 0 20 40 ... [--units 570,290,320,330]
Records are joined in order (stage B1, B2, C). Units are found per record from its own build (v2.map order = Main.f SyncUnitDyn call order, args Sbase / P0). Prints P, Q (Mvar), DVR, terminal voltage proxy and the Q-hold gain state per unit at each r.
"""
import argparse, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs")
ap = argparse.ArgumentParser(); ap.add_argument("recs", nargs="+"); ap.add_argument("--at", type=float, nargs="+", required=True)
ap.add_argument("--works", nargs="+", required=True, help="build folder of each record (its own channel map)")
ap.add_argument("--units", default="570,290,320,330"); A = ap.parse_args()
WK = os.environ.get("PSCAD_WORK", r"C:\PSCAD_work\claude-main")
def umap(work):
    """SyncUnit(n) -> (P0, Sbase): first appearance order in v2.map = SyncUnitDyn call order in Main.f (relay_report_thr.py method)."""
    bf = os.path.join(work if os.path.isabs(work) else os.path.join(WK, work), "v2.gf81_x86"); order = []
    for x in re.findall(r'Path="Main.0..(SyncUnit.\d+.):', open(os.path.join(bf, "v2.map"), encoding="latin-1").read()):
        if x not in order: order.append(x)
    fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read())
    cl = [[v.strip() for v in a.split(",")] for a in re.findall(r"CALL SyncUnitDyn.(?:[A-Za-z]\w*, *)?(.*?).\s*\n", fs, flags=re.S)][:len(order)]
    return {u: (float(v[5]), float(v[0])) for u, v in zip(order, cl)}
def rec(r, w):                                                    # a live / stopped stage: its outputs are still in the build folder
    fo = os.path.join(RUNS, r); bf = os.path.join(w if os.path.isabs(w) else os.path.join(WK, w), "v2.gf81_x86")
    return load(fo if os.path.exists(os.path.join(fo, "v2.infx")) else bf, "v2")
parts = [(*rec(r, w), umap(w)) for r, w in zip(A.recs, A.works)]
# Every stage is its own build and PSCAD renumbers SyncUnit(n) per build, while a build folder keeps only its last map. So only the
# last record's map is trusted; earlier records are mapped backwards by state continuity at the snapshot handover (POUT, QOUT, DVR,
# TMECH of each unit are equal on both sides of the snapshot).
from scipy.optimize import linear_sum_assignment
def state(t, c, u, te, side):
    n = min(len(t), *(len(c[f"{u}:{q}"]) for q in ("POUT", "QOUT", "DVR", "TMECH")))
    m = (t[:n] > te - 0.05) & (t[:n] <= te) if side < 0 else (t[:n] >= te) & (t[:n] < te + 0.05)
    return np.array([np.mean(np.asarray(c[f"{u}:{q}"][:n])[m]) for q in ("POUT", "QOUT", "DVR", "TMECH")])
for k in range(len(parts) - 2, -1, -1):
    (t0, c0, _), (t1, c1, m1) = parts[k], parts[k + 1]; te = t1[0] + 0.01
    u0 = sorted({x.split(":")[0] for x in c0 if "SyncUnit(" in x}); u1 = list(m1)
    cost = np.array([[np.abs(state(t0, c0, a, te, -1) - state(t1, c1, b, te, +1)).sum() for b in u1] for a in u0])
    ri, ci = linear_sum_assignment(cost)
    parts[k] = (t0, c0, {u0[i]: m1[u1[j]] for i, j in zip(ri, ci)})
    print(f"record {A.recs[k]} mapped by continuity at t {te:.2f}: max state mismatch {cost[ri, ci].max():.4f}")
UN = list(map(float, A.units.split(",")))
print("units per record:", [{int(p0): u for u, (p0, sb) in m.items() if p0 in UN} for _, _, m in parts])
def at(p0, q, r):
    for t, c, m_ in reversed(parts):
        u = next((u for u, (pp, sb) in m_.items() if pp == p0), None); name = f"{u}:{q}"
        if u and name in c and t[0] - 12 <= r <= t[min(len(t), len(c[name])) - 1] - 12:
            x = np.asarray(c[name]); n = min(len(t), len(x)); m = np.abs(t[:n] - 12 - r) < 0.25
            return float(np.mean(x[:n][m])) * (m_[u][1] if q in ("POUT", "QOUT") else 1.0)
    return float("nan")
print(f"{'r':>6} | " + " | ".join(f"G P0 {int(p):4d}: P MW  Q Mvar   DVR" for p in UN))
for r in A.at:
    print(f"{r:6.1f} | " + " | ".join(f"{at(p, 'POUT', r):9.0f} {at(p, 'QOUT', r):7.0f} {at(p, 'DVR', r):6.3f}" for p in UN))
