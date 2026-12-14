r"""Single report-fidelity score per fullnet_swing variant (RUNLOG S34c sec 73, agent claude-main): the go / no-go screen for PSCAD.

usage: python iberia_eq/pscad/fns_fidelity.py dumps/<prefix> [...] [--top 10]
(fns_score.py is a different tool: replay vs its own PSCAD record.)
Terms (normalised errors, summed; lower is better):
  frequency: f<49.5 / 49 / 48.5 crossing times vs [FR] Fig 1-10 (80.24 / 80.62 / 81.35), 1 per 0.25 s, capped at 3 (never = 3);
  frequency shape: RMS(f_model - f_report) over r 79.5-81.4, 1 per 0.2 Hz;
  voltage: RMS(V_MAD - La Cereal PMU) over r 79.0-81.4 ([FR] Fig 4-90), 1 per 15 kV; Madrid minimum vs 420 kV, 1 per 20 kV;
  tie: AC export zero crossing vs 80.27, 1 per 0.25 s; first export peak vs 3,416 MW, 1 per 1 GW;
  Catalonia: +5 if max |w_G2 / w_G3 - w_G4| > 2 Hz (slip), else 0.
A variant goes to PSCAD only if it clearly beats its own base on the total AND on the voltage terms, with Catalonia in step
(owner: make sure it is really promising before a 5 h run).
"""
import argparse, csv, glob, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "..", "..", "data")
sys.argv, ARGS = [sys.argv[0], "x"], sys.argv[1:]
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    import fns_report as R
ap = argparse.ArgumentParser(); ap.add_argument("pre", nargs="+"); ap.add_argument("--top", type=int, default=50); A = ap.parse_args(ARGS)
fi = np.array([(float(q["t_sim_s"]), float(q["f_iberia_Hz"])) for q in csv.DictReader(open(os.path.join(D, "targets_fig1-10.csv"), encoding="utf-8")) if q.get("f_iberia_Hz")]).T
rows = list(csv.DictReader(open(os.path.join(D, "targets_fig4-90.csv"), encoding="utf-8")))
tp = np.array([float(q["t_sim_s"]) for q in rows]); vp = np.array([float(q["V_pmu_pu"]) for q in rows]) * 400
REP = dict(f495=80.24, f49=80.62, f485=81.35, x0=80.27, xp=3416.0)
KEYS = ("f495", "f49", "f485", "fshape", "vMAD", "vmin", "tie0", "tiepk", "cat")
def score(f):
    d = np.load(f); t = d["t"]; s = R.score(t, d["mod_fIb"], d["mod_fCE"], d["mod_tieAC"])
    tc = lambda x, ref: 3.0 if not np.isfinite(x) else min(3.0, abs(x - ref) / 0.25)
    c = dict(f495=tc(s[3], REP["f495"]), f49=tc(s[4], REP["f49"]), f485=tc(s[8], REP["f485"]))
    m = (t >= 79.5) & (t <= 81.4); c["fshape"] = float(np.sqrt(np.mean((d["mod_fIb"][m] - np.interp(t[m], *fi)) ** 2))) / 0.2
    m = (t >= 79.0) & (t <= 81.4); c["vMAD"] = float(np.sqrt(np.mean((d["mod_MAD"][m] - np.interp(t[m], tp, vp)) ** 2))) / 15.0
    vm = float(np.min(d["mod_MAD"][(t > 79.5) & (t < 81.6)])); c["vmin"] = abs(vm - 420.0) / 20.0
    c["tie0"] = tc(s[5], REP["x0"]); c["tiepk"] = abs(s[6] - REP["xp"]) / 1000.0 if np.isfinite(s[6]) else 3.0
    ws = {x: d[x] for x in d.files if x.startswith("mod_we_")}; ref = [x for x in ws if "G4" in x][0]; mm = t <= 82.5
    dw = max(float(np.max(np.abs(ws[x][mm] - ws[ref][mm]))) for x in ws if "_G2_" in x or "_G3_" in x)
    c["cat"] = 5.0 if dw > 2.0 else 0.0
    return sum(c.values()), c, dw, vm
res = []
for pre in A.pre:
    for f in sorted(glob.glob(pre + "_*.npz")):
        try: tot, c, dw, vm = score(f)
        except Exception as e: print(f, "skipped:", type(e).__name__, e); continue
        res.append((tot, os.path.basename(f)[:-4], c, dw, vm))
res.sort()
print(f"{'variant':26s} {'TOTAL':>6s} | " + " ".join(f"{k:>6s}" for k in KEYS) + " | MADmin  dwCat")
for tot, nm, c, dw, vm in res[:A.top]:
    print(f"{nm:26s} {tot:6.2f} | " + " ".join(f"{c[k]:6.2f}" for k in KEYS) + f" | {vm:6.1f}  {dw:4.2f}")
