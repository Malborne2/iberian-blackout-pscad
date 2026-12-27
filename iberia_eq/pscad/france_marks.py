"""France swing of PSCAD records against the measurement: AC exchange, frequency, bus voltages every 0.25 s. RUNLOG sec 38.
usage: (PSCAD_RUNS set) python iberia_eq/pscad/france_marks.py <run> [<run> ..]   Voltage = 3-cycle PMU magnitude; exchange < 0 = import by Spain."""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from legacy_out import load; from pmu import pmu
g = np.arange(78, 82.4, .25); print(f"{'r':22s}" + "".join(f"{x:7.2f}" for x in g))
for run in sys.argv[1:]:
    t, c = load(os.path.join(os.environ["PSCAD_RUNS"], run), "v2"); r = t - 12; m = (r > 76.3) & (r < 82.45); p = c["PFR"]; print(run)
    n = 20; p = np.convolve(p, np.ones(n) / n, "same"); z = np.flatnonzero(m & (r > 78.5) & (p > 0)); e0 = r[z[0]] if len(z) else 81; w = m & (r > 78) & (r < e0); i = np.argmin(np.where(w, p, 9e9)); zc = r[z[0]] if len(z) else np.nan
    e = m & (r > zc) & (r < zc + .6); print(f"  AC import {-p[i]:.0f} MW @ {r[i]:.2f}, zero {zc:.2f}, export {p[e].max():.0f} MW" + (f", ties open {r[np.flatnonzero(c['BRKFR'] > .5)[0]]:.2f}" if (c.get("BRKFR", np.zeros(1)) > .5).any() else ""))
    print(f"  {'AC exchange':20s}" + "".join(f"{np.interp(x, r, p):7.0f}" for x in g))
    for b in ("CAR", "MAD", "ARA", "N", "CAT", "FR"):
        k = [f"V_{b}[{j}]" for j in (1, 2, 3)]
        if k[0] not in c: continue
        q = pmu(t[m], c[k[0]][m], c[k[1]][m], c[k[2]][m], cycles=3); a = q["t"] - 12; s = (a > zc - .1) & (a < zc + .5)
        print(f"  {b + ' kV (min %.0f)' % np.nanmin(q['V'][s]):20s}" + "".join(f"{np.interp(x, a, q['V']):7.0f}" for x in g))
        if b in ("CAR", "MAD"): f = q["f"]; print(f"  {'f ' + b:20s}" + "".join(f"{np.interp(x, a, f):7.2f}" for x in g))
