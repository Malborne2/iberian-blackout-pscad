r"""Emergent overvoltage relay settings (threshold AND delay) for the named plants and the zone aggregates (RUNLOG S34 sec 198, owner:
every relay trip emergent).

usage: python iberia_eq\pscad\relay_emergent.py <forced run> --prefix <B2 run> [--zones A2_BAD:78.2,A8_PTS:79.25,..] [--tmax 2.0]
On a recorded stage-C path with the trips forced at their report times: VMF = lag(VDF, Trel) as the relay sees it (carried over from the
B2 record); h(t) = the level held for the last Tt seconds; M(t) = the highest h so far. A threshold thr trips at the first t with
h(t) > thr. Only the path BEFORE the plant's own forced trip counts: its trip raises its own bus voltage, which the emergent relay never
sees (first version used it: v48emA, Badajoz 4a never tripped). thr = M(target - 0.03), and the rise J = M(target - 0.005) - M(target - 0.15)
says how well the path defines the target (pu; 0 = this delay cannot give it). relay_report_thr.py keeps the built delay; here the delay is scanned (0.02 .. --tmax s)
and the one with the largest J is taken. Feasible: J >= 0.0005 pu (0.2 kV). Prints the make_stagec keys rvt= / rtt= and zset=.
The real run's path differs once a relay moves: verify in PSCAD."""
import argparse, os, re, sys
import numpy as np
from scipy.ndimage import minimum_filter1d
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
REPT = {"R2_Badajoz4a": 76.443, "R3_Badajoz4b": 76.820, "R4_Badajoz5b1": 77.520, "R7_BadajozTS3": 78.360, "R5_Segovia": 77.940,
        "R8_Caceres": 78.410, "R6_Sevilla": 77.780, "R11_Cuenca": 78.951, "R10_Malaga": 78.846, "R9_Cadiz": 78.680}   # Table 3-3
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--prefix", required=True); ap.add_argument("--zones", default="")
ap.add_argument("--target", default="", help="move a named target, e.g. R6_Sevilla:78.2"); ap.add_argument("--scan", help="relay: J over targets r 77.7-79 (robust setting search)")
ap.add_argument("--tmin", type=float, default=0.02, help="shortest delay [s]; short delays react to every ripple"); ap.add_argument("--tmax", type=float, default=2.0); ap.add_argument("--jmin", type=float, default=0.0005); A = ap.parse_args()
def inst(run, work):
    bf = os.path.join(work, "v2.gf81_x86"); order = []
    for x in re.findall(r'Path="Main.0..(RES_Plant.\d+.):', open(os.path.join(bf, "v2.map"), encoding="latin-1").read()):
        if x not in order: order.append(x)
    fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read())
    cl = [[v.strip() for v in a.split(",")] for a in re.findall(r"CALL RES_PlantDyn.(.*?).\s*\n", fs, flags=re.S)]
    return {v[2][2:]: (i, v) for i, v in zip(order, cl)}
root = os.environ["PSCAD_WORK"]; rec = lambda n: load(os.path.join(os.environ["PSCAD_RUNS"], n), "v2")
I = inst(A.run, os.path.join(root, A.run[:-1])); IP = inst(A.prefix, os.path.join(root, A.prefix[:-1]))
t, c = rec(A.run); r = t - 12; tp, cp = rec(A.prefix); rp = tp - 12
T = dict(REPT); T.update({k: float(v) for k, v in (x.split(":") for x in A.target.split(",") if x)}); Z = {k: float(v) for k, v in (x.split(":") for x in A.zones.split(",") if x)}; T.update(Z); rv, rt, zs = [], [], []
print(f"{'relay':15s} {'target':>7s} {'Tt':>5s} {'thr pu':>7s} {'kV':>6s} {'J kV':>6s}  trip on path")
for nm, tg in T.items():
    i, v = I[nm]; trel = float(v[28]); sb = float(v[3]); a = np.concatenate([cp[IP[nm][0] + ":VDF"][(rp >= 70) & (rp < r[0])], c[i + ":VDF"]])
    x = np.concatenate([rp[(rp >= 70) & (rp < r[0])], r]); dt = float(np.median(np.diff(r))); f = np.empty_like(a); f[0] = a[0]; k_ = dt / max(trel, dt)
    for k in range(1, len(a)): f[k] = f[k - 1] + (a[k] - f[k - 1]) * k_
    if A.scan == nm:
        print(f"scan {nm}: rise J [kV] of the held level over the 0.15 s before the target; columns = delay s"); TT = (0.1, 0.2, 0.3, 0.5, 0.7, 0.9, 1.1, 1.3, 1.5); print("   r   " + " ".join(f"{q:6.1f}" for q in TT))
        for tq in np.arange(77.7, 79.3, 0.1):
            o = []
            for tt in TT:
                h = minimum_filter1d(f, int(round(tt / dt)), origin=(int(round(tt / dt)) - 1) // 2, mode="nearest"); M = np.maximum.accumulate(h); o.append((M[np.searchsorted(x, tq - 0.005)] - M[np.searchsorted(x, tq - 0.15)]) * 400)
            print(f"{tq:7.2f}" + " ".join(f"{q:6.2f}" for q in o))
    best = None
    for tt in np.r_[0.02, 0.05, np.arange(0.1, A.tmax + 1e-6, 0.05)]:
        if tt < A.tmin: continue
        n = max(1, int(round(tt / dt))); h = minimum_filter1d(f, n, origin=(n - 1) // 2, mode="nearest"); M = np.maximum.accumulate(h)
        at = lambda q: M[np.searchsorted(x, q)]; J = at(tg - 0.005) - at(tg - 0.15)
        if best is None or J > best[0] + 1e-5: best = (J, tt, at(tg - 0.03), x[np.argmax(h > at(tg - 0.03))])
    J, tt, thr, tr = best; ok = J >= A.jmin
    print(f"{nm:15s} {tg:7.3f} {tt:5.2f} {thr:7.4f} {thr * 400:6.1f} {J * 400:6.2f}  {tr:.3f}{'' if ok else '   NOT FEASIBLE on this path (voltage does not rise here)'}")
    if nm in Z: zs.append(f"{nm}:{thr:.4f}:{tt:.2f}" + ("" if ok else ":X"))
    else: rv.append(f"{sb:g}:{thr:.4f}"); rt.append(f"{sb:g}:{tt:.2f}")
print("rvt=" + ",".join(rv)); print("rtt=" + ",".join(rt)); print("zset=" + ",".join(zs)) if zs else None
