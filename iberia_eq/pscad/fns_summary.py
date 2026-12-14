r"""One-line summary per fullnet_swing variant (RUNLOG S34c sec 58, agent claude-main).

usage: python iberia_eq/pscad/fns_summary.py dumps/<prefix> [dumps/<prefix2> ...]
Per dump: f<49.5 / 49 / 48.5 (Iberia), f_CE at r 80.0, AC export zero crossing and first peak (fns_report.score), Madrid hub
minimum over r 79.5-81.6 and its time (report La Cereal 420 kV at r 80.43), CAT minimum, max |w_G2 / w_G3 - w_G4| (Hz; the
Catalan slip criterion, ~1-1.4 Hz = in step in the validated runs, > 2 = slipping).
"""
import glob, os, sys
import numpy as np
sys.argv, ARGS = [sys.argv[0], "x"], sys.argv[1:]
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    import fns_report as R                                       # reuse its score() and the report row
print(f"{'variant':16s} f<49.5  f<49  f<48.5  fCE@80 | exp0x  peak@r       | MADmin @r      | CATmin | dwG2 dwG3")
print(f"{'report':16s} 80.24  80.62  81.35  49.878 | 80.27  3416@80.54   | 420.0 @80.43   |    -   |   -")
for pre in ARGS:
    for f in sorted(glob.glob(pre + "_*.npz")):
        d = np.load(f)
        if "mod_fIb" not in d.files: continue
        t = d["t"]; s = R.score(t, d["mod_fIb"], d["mod_fCE"], d["mod_tieAC"]); m = (t > 79.5) & (t < 81.6)
        v = d["mod_MAD"]; k = np.argmin(np.where(m, v, 1e9))
        ws = {x: d[x] for x in d.files if x.startswith("mod_we_")}; ref = [x for x in ws if "G4" in x][0]; mm = t <= 82.5
        dw = [float(np.max(np.abs(ws[x][mm] - ws[ref][mm]))) for x in sorted(ws) if "_G2_" in x or "_G3_" in x]
        nm = os.path.basename(f)[len(os.path.basename(pre)) + 1:-4]
        print(f"{nm:16s} {s[3]:5.2f}  {s[4]:5.2f}  {s[8]:5.2f}  {s[0]:6.3f} | {s[5]:5.2f}  {s[6]:4.0f}@{s[7]:5.2f}   | {v[k]:5.1f} @{t[k]:5.2f}   | {np.min(d['mod_CAT'][m]):5.1f}  | " + " ".join(f"{x:4.2f}" for x in dw))
