r"""Oscillation diagnosis of a PSCAD run window (S31 sec 101): dominant frequency of a bus voltage and who takes part.

usage: python iberia_eq\pscad\osc_diag.py <run under v2_runs> --win 80.6 81.3 [--bus WAN] [--t0 12]
Prints the dominant frequency of the bus voltage (3-cycle PMU, detrended, Hann window FFT) and, at that frequency, the
amplitude of: every SyncUnit / PumpUnit speed (Wspd) and P / Q output, every RES_Plant active / reactive current (ID / IQ)
and q-axis voltage (VQ, the plant's synchronisation error), each with its phase against the bus voltage. Largest first.
Also the spread of the Iberian machine speeds over the window (a large spread = machines slipping against each other).
"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--win", type=float, nargs=2, required=True)
ap.add_argument("--bus", default="WAN"); ap.add_argument("--t0", type=float, default=12.0); a = ap.parse_args()
t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), a.run), "v2"); r = t - a.t0
q = pmu(t, c[f"V_{a.bus}[1]"], c[f"V_{a.bus}[2]"], c[f"V_{a.bus}[3]"], cycles=3); qr = q["t"] - a.t0
g = np.arange(a.win[0], a.win[1], 0.005)
def comp(x, tx):
    y = np.interp(g, tx, x); y = y - np.polyval(np.polyfit(g, y, 1), g); w = np.hanning(len(y)); Y = np.fft.rfft(y * w)
    f = np.fft.rfftfreq(len(y), 0.005); return f, Y, y
f, YV, yv = comp(q["V"], qr); k = 1 + int(np.argmax(np.abs(YV[1:])) )
f0 = f[k]; amp = lambda Y: 4 * np.abs(Y[k]) / len(g); ph0 = np.angle(YV[k])
print(f"{a.run} window r {a.win[0]:g}-{a.win[1]:g}: {a.bus} voltage dominant {f0:.2f} Hz, amplitude {amp(YV):.1f} kV (p-p of detrended {np.ptp(yv):.1f} kV)")
rows = []
for n, x in c.items():
    if not any(n.endswith(s) for s in (":Wspd", ":POUT", ":QOUT", ":ID", ":IQ", ":VQ")): continue
    _, Y, _ = comp(x, r); rows.append((amp(Y), n, np.degrees(np.angle(Y[k]) - ph0) % 360))
rows.sort(reverse=True)
for grp in (":Wspd", ":POUT", ":QOUT", ":ID", ":IQ", ":VQ"):
    sel = [x for x in rows if x[1].endswith(grp)][:6]
    print(f"  {grp[1:]:5s} " + "; ".join(f"{n.split(':')[0]} {A:.3g} @{p:.0f}deg" for A, n, p in sel))
ws = [x for n, x in c.items() if n.startswith("SyncUnit") and n.endswith(":Wspd")]
if ws:
    W = np.array([np.interp(g, r, x) for x in ws]); print(f"  SyncUnit speed spread over the window: max {np.ptp(W, axis=0).max():.4f} pu (mean {np.ptp(W, axis=0).mean():.4f})")
