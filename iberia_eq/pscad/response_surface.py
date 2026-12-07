r"""Response surface of the relay-threshold fraction (S32 sec 30, agent claude-mac).

usage: python iberia_eq/pscad/response_surface.py score_UW.txt [score_cmX.txt ...] [--predict X1=0.15:0.15,...] [--out txt]
rvt = D6 + f (relay_report_thr fit - D6) per named relay (stagec_v23g2_cmW / cmX); fa = f of the early relays, fl = f of the late
group (TS3 120, Caceres 87.22, Cadiz 170, Malaga 171.11, Cuenca 588.89). Metrics from report_overlay.py --score (model - report):
eb / ec = Carmona mean error vs Fig 3-7b r 80-81.4 / 81.4-83.7 [kV], f49 = f < 49 Hz crossing [s], brk = BRKFR [s], sl1 / sl2 =
border pole slips (absolute r; report ~80.4 / ties 81.40), ex0 = exchange zero crossing [s] (report 80.26).
Fit: metric = b0 + b1 fa + b2 fl by least squares on the runs whose cascade completes (BRKFR present, no Catalonia slip); the
cascade dies for fa >= 0.40 (W2, W3), so predictions there are flagged. A pre-registered prediction of a batch is printed before
its runs finish and checked after (sec 30).
"""
import argparse, numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("scores", nargs="+"); ap.add_argument("--predict", default="")
ap.add_argument("--out"); A = ap.parse_args()
F = {"U4": (0, 0), "W1": (.25, .25), "W2": (.40, .40), "W3": (.55, .55), "W4": (0, .40), "W5": (0, .70), "W7": (0, 1.0),
     "X1": (.15, .15), "X2": (.20, .20), "X3": (.30, .30), "X4": (.35, .35), "X5": (.25, .55), "X6": (.25, .70)}
R = {}
for fn in A.scores:
    for l in open(fn, encoding="utf-8"):
        p = l.split(); k = p[0].replace("v23g2c_", "").rstrip("c")
        if k in F: R[k] = {a: float(b) for a, b in (x.split("=") for x in p[1:])}
KEYS = ("eb", "ec", "pk", "f49.5", "f49", "f48", "brk", "sl1", "sl2", "ex0")
ok = [k for k in R if np.isfinite(R[k].get("brk", np.nan)) and np.isfinite(R[k].get("f48", np.nan))]
L = [f"response_surface.py: fitted on {ok} (cascade completes, Catalonia in step); excluded {[k for k in R if k not in ok]}"]
X = np.array([[1, *F[k]] for k in ok]); co = {}
for m in KEYS:
    y = np.array([R[k][m] for k in ok]); co[m], *_ = np.linalg.lstsq(X, y, rcond=None)
    res = y - X @ co[m]; L.append(f"  {m:6s} = {co[m][0]:+7.2f} {co[m][1]:+7.2f} fa {co[m][2]:+7.2f} fl   (resid rms {np.sqrt(np.mean(res**2)):.2f})")
L.append(f"{'run':4s} {'fa':>5s} {'fl':>5s} | " + " ".join(f"{m:>12s}" for m in KEYS) + "   (pred / rec)")
pr = dict((x.split("=")[0], tuple(map(float, x.split("=")[1].split(":")))) for x in A.predict.split(",") if x)
for k in sorted(set(R) | set(pr), key=lambda q: (q[0], q)):
    fa, fl = pr.get(k, F.get(k, (np.nan, np.nan))); x = np.array([1, fa, fl])
    cells = []
    for m in KEYS:
        p_ = x @ co[m]; r_ = R.get(k, {}).get(m, np.nan); cells.append(f"{p_:6.2f}/{r_:5.2f}" if np.isfinite(r_) else f"{p_:6.2f}/  -  ")
    L.append(f"{k:4s} {fa:5.2f} {fl:5.2f} | " + " ".join(f"{c:>12s}" for c in cells) + ("   ! fa >= 0.40: cascade died in W2 / W3" if fa >= 0.4 else ""))
t = "\n".join(L); print(t)
if A.out: open(A.out, "w", encoding="utf-8").write(t + "\n")
