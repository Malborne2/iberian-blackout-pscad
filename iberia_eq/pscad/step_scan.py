r"""What moves together with the voltage step of a stage-C record: grid of V / f / unit Q / RES Q around a time, and the channels with the largest jump (RUNLOG S34 sec 222).
usage: python iberia_eq\pscad\step_scan.py <run> <r0> <r1> [--bus CAR] (env PSCAD_RUNS). Finds the largest 60 ms rise of the bus voltage in r0..r1, lists on/off channels that change within 0.25 s of it."""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from legacy_out import load; from pmu import pmu
run, a, b = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]); bus = sys.argv[sys.argv.index("--bus") + 1] if "--bus" in sys.argv else "CAR"
t, c = load(os.path.join(os.environ["PSCAD_RUNS"], run), "v2"); r = t - 12; B = sorted({k[2:-3] for k in c if k.startswith("V_") and k.endswith("[1]")}); U = {}
for x in B:
    p = pmu(t, *(c[f"V_{x}[{k}]"] for k in (1, 2, 3)), cycles=1); U[x] = (np.asarray(p["t"]) - 12, np.asarray(p["V"]))
q, v = U[bus]; m = np.flatnonzero((q > a) & (q < b)); d = np.array([np.interp(q[i] + .06, q, v) - v[i] for i in m]); j = m[d.argmax()]; T = q[j] + .03
print(f"{run}: largest 60 ms rise of {bus} {d.max():+.1f} kV at r {T:.3f}")
G = np.arange(T - .3, T + .31, .05); print("r       " + " ".join(f"{x:7.2f}" for x in G))
for x in B: print(f"V {x:6s}" + " ".join(f"{np.interp(g, *U[x]):7.1f}" for g in G))
w = lambda y, g: float(np.mean(y[np.abs(r - g) < .01])); J = []
for k, y in c.items():
    if k.startswith("V_"): continue
    s = (r > T - .25) & (r < T + .25); z = y[s]; hi, lo = z.max(), z.min()
    if len(np.unique(np.round(z, 6))) <= 3 and hi > lo: i = np.flatnonzero(np.diff(z)); J.append(f"{k}: {z[0]:g} -> {z[-1]:g} at r {r[s][i[0]]:.3f}")
print("switching channels:", *J, sep="\n  ")
S = []
for k, y in c.items():
    if k.startswith("V_") or ":I" in k and not k.endswith((":ID", ":IQ")): continue
    x0, x1 = np.mean(y[(r > T - .12) & (r < T - .04)]), np.mean(y[(r > T + .06) & (r < T + .14)]); p0 = np.mean(y[(r > T - .5) & (r < T - .42)]); sc = np.ptp(y[(r > 76.2) & (r < 83)]) + 1e-9
    if np.std(y[(r > T - .12) & (r < T - .04)]) < .15 * sc: S.append((abs(x1 - x0) / sc, k, p0, x0, x1))
print("largest steady jumps (share of own range), value 0.45 s before | just before | after")
for s, k, p0, x0, x1 in sorted(S, reverse=True)[:45]: print(f"  {s:5.2f} {k:32s} {p0:10.3f} {x0:10.3f} {x1:10.3f}")
