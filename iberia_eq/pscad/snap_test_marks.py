"""Key marks of the snapshot test (RUNLOG sec 61, agent claude-paper): swing, dip, frequency and relay times. usage: snap_test_marks.py <truth> <patched> <unpatched>"""
import sys, re, numpy as np; A = sys.argv[1:4]; sys.argv = ["x", *A]
import io, contextlib, os, runpy
with contextlib.redirect_stdout(io.StringIO()): m = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "snap_test_cmp.py"))
g, I, D, k, ks = m["g"], m["I"], m["D"], m["k"], m["ks"]; car = next(c for c in m["V"] if "V_CAR" in c); R = []
tr = [c for c in D[0][2] if re.search(r"(^|:)T_[RA]\d", c)]
for d in D:
    p, v, f = I(d, "Main(0):PFR" if "Main(0):PFR" in d[2] else next(c for c in d[2] if c.endswith("PFR"))), I(d, car), np.mean([I(d, c) for c in k], 0) * ks / 1e3
    w = (g > 79) & (g < 80.5); i = np.flatnonzero(w)[p[w].argmin()]; z = i + np.flatnonzero(p[i:] > 0)[0]; e = z + p[z:z + 200].argmax(); u = (g > 80) & (g < 81.3); q = np.flatnonzero(u)[v[u].argmin()]
    s = {c: d[1][:, d[2][c]] for c in tr}; t = {c.split(":")[-1]: (lambda j: round(float(d[0][j[0]]), 3) if len(j) else None)(np.flatnonzero(abs(y - y[0]) > .5 * max(abs(y - y[0]).max(), .5))) for c, y in s.items()}
    R.append((p, v, f, t)); print(f"import {-p[i]:.0f} MW @ {g[i]:.2f} | zero {g[z]:.3f} | export {p[e]:.0f} @ {g[e]:.2f} | Carmona min {v[q]:.1f} kV @ {g[q]:.2f} | f at 80 {np.interp(80, g, f):.3f}, 81 {np.interp(81, g, f):.3f}, 82 {np.interp(82, g, f):.3f} Hz")
for j, n in ((1, "patched"), (2, "unpatched")):
    print(n, "largest deviation from the truth to r 80 / 81 / 82:", "; ".join(f"{q} " + " / ".join(f"{abs(R[j][x] - R[0][x])[(g > 76.1) & (g <= h)].max() * s:.1f}" for h in (80, 81, 82)) + u for x, q, s, u in ((0, "exchange", 1, " MW"), (1, "Carmona", 1, " kV"), (2, "mean frequency", 1e3, " mHz"))))
print("trip times truth | patched - truth | unpatched - truth [s]"); [print(f"  {c:18s} {t} | " + " | ".join(f"{R[j][3][c] - t:+.3f}" if R[j][3][c] is not None and t is not None else str(R[j][3][c]) for j in (1, 2))) for c, t in R[0][3].items()]
