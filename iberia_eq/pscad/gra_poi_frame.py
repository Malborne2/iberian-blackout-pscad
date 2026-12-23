"""S36 sec 5: Granada relay frame. The RES_Plant relay with MeasSide 1 uses VPOIRMS = DGTL_RMS(64 samples) of VA_PU, the plant
terminal phase-A voltage with converter ripple, not the GRA_TS bus. This prints, for the plant that tripped (or the one with
TRIP rising near --trip t), sqrt(2) x 1-cycle RMS of VA_PU next to GRA_TS (3-cycle PMU, pu of 400 kV) at listed report times r.
usage: python iberia_eq\\pscad\\gra_poi_frame.py <run folder or build folder> r1,r2,... [--trip t]
"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from legacy_out import load
from pmu import pmu
d = sys.argv[1]; rs = [float(x) for x in sys.argv[2].split(",")]
tt = float(sys.argv[sys.argv.index("--trip") + 1]) if "--trip" in sys.argv else None
t, c = load(d, "v2"); t = np.asarray(t); g = None
for k in c:
    if k.endswith(":TRIP"):
        x = np.asarray(c[k])[:len(t)]
        if x.max() > 0.5:
            ti = t[np.argmax(x > 0.5)]
            if tt is None or abs(ti - tt) < 0.1: g = k.split(":")[0]; print(f"{g} trips at t {ti:.3f} (r {ti - 12:.3f})"); break
if g is None: sys.exit("no tripped plant found")
va = np.asarray(c[f"{g}:VA_PU"]); n = min(len(t), len(va)); dt = t[1] - t[0]; w = max(1, int(round(0.02 / dt)))
rms = np.sqrt(2 * np.convolve(va[:n] ** 2, np.ones(w) / w, mode="full")[:n])
ph = [np.asarray(c[f"V_GRA_TS[{j}]"]) for j in (1, 2, 3)]; m = min(n, *map(len, ph)); q = pmu(t[:m], *(x[:m] for x in ph), cycles=3)
for r in rs:
    a = (t[:n] - 12 > r - 0.15) & (t[:n] - 12 <= r); b = (q["t"] - 12 > r - 0.15) & (q["t"] - 12 <= r)
    print(f"r {r:7.2f}  POI-RMS {rms[a].mean():.4f} (max {rms[a].max():.4f})  GRA_TS {q['V'][b].mean() / 400:.4f} pu = {q['V'][b].mean():.1f} kV")
