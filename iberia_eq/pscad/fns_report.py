r"""Report-side score of fullnet_swing.py variants (RUNLOG S34 sec 2, agent claude-main): what each lever does to the slip phase.

usage: python iberia_eq\pscad\fns_report.py dumps/<tag> [--hvdc 1000]
From the dumps (FULLNET_DUMP): Iberian median speed (fIb), CE speed (fCE), AC export Spain -> France (tieAC). Report: Fig 1-10
(f Iberia, f CE), Fig 4-91 PMU net exchange (export > 0; AC = net - HVDC, HVDC taken as --hvdc MW export, [FR] p.136: 2 x 500 MW
until r 84). Prints: f_CE at r 80.0, Iberian f at 80.5 / 81.0, the 49.5 / 49.0 Hz crossings, the import -> export zero crossing of the
AC tie and the first export peak (MW, r). Report: 49.5 / 49.0 at 80.18 / 80.60 ([FR] p.197-200); AC export zero ~80.1, peak ~5.4 GW
AC at ~80.55 (Fig 4-91 net 4.4 GW + HVDC; [CA] p.105 5,587 MW at 20.520).
"""
import argparse, csv, glob, os
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ap = argparse.ArgumentParser(); ap.add_argument("tag"); ap.add_argument("--hvdc", type=float, default=1000.0); A = ap.parse_args()
def ref(name, col):
    rows = list(csv.DictReader(open(os.path.join(ROOT, "data", f"targets_{name}.csv"), encoding="utf-8")))
    pts = [(float(r_["t_sim_s"]), float(r_[col])) for r_ in rows if r_.get(col) not in ("", None) and r_["t_sim_s"]]
    return np.array([p[0] for p in pts]), np.array([p[1] for p in pts])
fib_r, fce_r, ex_r = ref("fig1-10", "f_iberia_Hz"), ref("fig1-10", "f_CE_Hz"), ref("fig4-91", "P_pmu_MW")
def cross(t, f, thr):
    j = np.flatnonzero(f < thr); return float(t[j[0]]) if len(j) else np.nan
def score(t, fib, fce, ex):
    k = lambda x: float(np.interp(x, t, fib)); z = np.flatnonzero((ex[:-1] < 0) & (ex[1:] >= 0) & (t[:-1] > 79.5))
    tz = float(t[z[0]]) if len(z) else np.nan
    m = (t > (tz if np.isfinite(tz) else 79.5)) & (t < (tz + 1.0 if np.isfinite(tz) else 82)); jp = np.argmax(np.where(m, ex, -np.inf))
    return (float(np.interp(80.0, t, fce)), k(80.5), k(81.0), cross(t, fib, 49.5), cross(t, fib, 49.0), tz, float(ex[jp]), float(t[jp]),
            cross(t, fib, 48.5), cross(t, fib, 48.0))
hdr = f"{'':12s} f_CE@80.0  fIb@80.5  fIb@81.0  f<49.5  f<49.0 | AC export: 0-cross  peak MW @ r | f<48.5  f<48.0"
print(hdr)
tr = np.linspace(79.0, 82.3, 3301)
rep = score(tr, np.interp(tr, *fib_r), np.interp(tr, *fce_r), np.interp(tr, *ex_r) - A.hvdc)
fmt = lambda s: f"  {s[0]:7.3f}   {s[1]:7.3f}   {s[2]:7.3f}  {s[3]:6.2f}  {s[4]:6.2f} |   {s[5]:6.2f}   {s[6]:6.0f} @ {s[7]:5.2f} | {s[8]:6.2f}  {s[9]:6.2f}"
print(f"{'report':12s}" + fmt(rep))
for f in sorted(glob.glob(A.tag + "_*.npz")):
    d = np.load(f)
    if "mod_fIb" not in d.files: continue
    nm = os.path.basename(f)[len(os.path.basename(A.tag)) + 1:-4]
    print(f"{nm:12s}" + fmt(score(d["t"], d["mod_fIb"], d["mod_fCE"], d["mod_tieAC"])))
    if "mod_recFIb" in d.files and "mod_recPfr" in d.files and nm == "base":       # the PSCAD record itself, same metrics
        print(f"{'  (PSCAD)':12s}" + fmt(score(d["t"], d["mod_recFIb"], d["mod_recFCE"], d["mod_recPfr"])))
