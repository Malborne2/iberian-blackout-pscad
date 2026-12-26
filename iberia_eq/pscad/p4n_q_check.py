r"""S36 sec 98 (paper condition 2, replaces the r 5 voltage stop): P4n condensers' Q next to their bus voltages at report time --r (window
r .. r+1) against r 0-1. Expected: where the bus voltage rose, Q fell (absorbs more); every Q above -0.45 pu of the rating (UEL).
Condensers: P0 0.1 ... 0.6 = SCE, BAD, SE, VAL, CAC, NW (condenser_state_p4n3.json order, patch_condensers --layout).
usage: python iberia_eq\pscad\p4n_q_check.py --rec <record folder or name> --build C:\PSCAD_work\claude-main\v76p4nk --r 20
"""
import argparse, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from legacy_out import load; from pmu import pmu
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs")
ap = argparse.ArgumentParser(); ap.add_argument("--rec", required=True); ap.add_argument("--build", required=True); ap.add_argument("--r", type=float, required=True); a = ap.parse_args()
BUS = {0.1: "SCE", 0.2: "BAD", 0.3: "SE", 0.4: "VAL", 0.5: "CAC", 0.6: "NW"}
rec = os.path.join(RUNS, a.rec)
f = open(os.path.join(a.build, "v2.gf81_x86", "Main.f"), encoding="utf-8", errors="replace").read().replace("&\n     &", "")
calls = [[x.strip() for x in m.group(1).split(",")] for m in re.finditer(r"CALL SyncUnitDyn\(([^)]*)\)", f)]
inf = open(os.path.join(rec, "v2.infx"), encoding="utf-8", errors="replace").read()
ch = sorted((int(i), n) for n, i in re.findall(r'<Analog name="Main\(0\)\\(SyncUnit\(\d+\)):POUT" index="(\d+)"', inf))
t, c = load(rec, "v2"); r = t - 12.0
if r[-1] < a.r + 1: sys.exit(f"record reaches r {r[-1]:.2f}, needs {a.r + 1}")
def mean(x, lo, hi): m = (r >= lo) & (r < hi); return float(np.mean(x[m]))
bad = []
print(f"P4n condensers at r {a.r:g}-{a.r + 1:g} vs r 0-1 ({a.rec})")
for (_, n), k in zip(ch, calls):
    S, P0 = float(k[1]), round(float(k[6]), 1)
    if P0 not in BUS: continue
    b = BUS[P0]; q = np.asarray(c[n + ":QOUT"]).ravel() * S
    p = pmu(t, *(c[f"V_{b}[{j}]"] for j in (1, 2, 3)), cycles=3); rv = p["t"] - 12.0
    vm = lambda lo, hi: float(np.nanmean(p["V"][(rv >= lo) & (rv < hi)]))
    q0, q1, v0, v1 = mean(q, 0, 1), mean(q, a.r, a.r + 1), vm(0, 1), vm(a.r, a.r + 1)
    dq, dv = q1 - q0, v1 - v0; lim = -0.45 * S
    ok = q1 > lim and not (dv > 0.2 and dq >= 0) and not (dv < -0.2 and dq <= 0)
    if not ok: bad.append(b)
    print(f"  {'ok  ' if ok else 'FLAG'} {b:4s} S {S:5.0f}: V {v0:6.1f} -> {v1:6.1f} kV (dV {dv:+5.2f}); Q {q0:+7.1f} -> {q1:+7.1f} Mvar (dQ {dq:+7.1f}; UEL {lim:.0f}); {dq / dv if abs(dv) > 0.05 else float('nan'):+6.1f} Mvar/kV")
print("Q CHECK: " + ("FLAG " + ", ".join(bad) if bad else "Q falls where V rises, within the UEL"))
