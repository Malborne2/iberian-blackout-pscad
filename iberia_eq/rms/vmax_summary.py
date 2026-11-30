r"""Pre-event 400 kV maximum per bus in twin runs (S31 sec 75: voltage-maximum study, report <= 435 kV, [FR] p.123).

usage: python vmax_summary.py sweep/cal_vm_base.npz [more.npz ...] [--rmax 76]
Prints, per run: overall max and its bus / report time, per-bus max (400 kV buses), Q of the units and RES near the max.
Real time detected as t[-1] > 50 (r = t - 12), else r = (t - 12) * 5.
"""
import sys, numpy as np
args = [a for a in sys.argv[1:] if a.endswith(".npz")]; rmax = 76.0
if "--rmax" in sys.argv: rmax = float(sys.argv[sys.argv.index("--rmax") + 1])
for f in args:
    d = np.load(f, allow_pickle=True); t = d["t"]; b = list(d["buses"]); V = d["V"]
    V = V if V.shape[0] == len(b) else V.T
    r = t - 12 if t[-1] > 50 else (t - 12) * 5; w = (r >= 0) & (r < rmax)
    kv = V[:, w] * (400 if V.max() < 5 else 1)
    k = np.unravel_index(np.argmax(kv), kv.shape)
    print(f"{f}: max {kv[k]:.1f} kV at {b[k[0]]} r {r[w][k[1]]:.1f}")
    top = np.argsort(-kv.max(1))[:8]
    print("  " + "  ".join(f"{b[i]} {kv[i].max():.1f}" for i in top))
    import csv, os
    R = list(csv.DictReader(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "targets_fig3-7a.csv"))))
    tr = np.array([float(x["t_sim_s"]) for x in R]); vr = np.array([float(x["Vmax_400kV"]) for x in R]); vm = kv.max(0); rw = r[w]
    print("  r     model  report(Fig 3-7a)")
    for rr in (0, 20, 40, 55, 58, 62, 66, 70, 73, 75, 76):
        print(f"  {rr:4.0f}  {np.interp(rr, rw, vm):6.1f}  {np.interp(rr, tr, vr):6.1f}")
