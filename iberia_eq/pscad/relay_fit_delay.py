r"""S36 sec 9: fit a named RES OV relay (Vt1, Tt1) on the JOINED B1 + B2 + C path, so a delay may span the r 55 / r 76 restarts.
relay_refit_one.py demands Vt1 above every pre-76 value; with a long delay (e.g. [CA] p.94-95 Badajoz: > 435 kV for > 1.5 s) the
relay may cross earlier as long as no crossing lasts Tt1. Valid only if the chosen setting is then built from r 0 (or at least in
B2 and C): a relay parked in B2 restarts its timer at r 76.
usage: python iberia_eq\pscad\relay_fit_delay.py NAME rec:build [rec:build ...]  (records in time order, e.g. B1, B2, C)
env: TARGET (r, default 76.443), VLO / VHI (kV, default 432.6 / 437.3 = [FR] Table 3-3 4a), TT (comma list of Tt1, default 0.1..3.0),
     TRELV (measuring lag, default each build's own), TOL (s, 0.03), TRACE (comma list of r: print VMF there), EVAL (Vt1:Tt1,... : print the trip time of given settings and stop)
"""
import os, re, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from legacy_out import load
name = sys.argv[1]; root = os.environ.get("PSCAD_RUNROOT", r"C:\PSCAD_work\claude-main"); runs = os.environ.get("PSCAD_RUNS", os.path.join(root, "v2_runs"))
def vdf_of(rb):
    rec, bld = rb.split(":"); bf = os.path.join(root, bld, "v2.gf81_x86")
    mp = open(os.path.join(bf, "v2.map"), encoding="latin-1").read()
    fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read())
    cl = [[v.strip() for v in a.split(",")] for a in re.findall(r"CALL RES_PlantDyn\((.*?)\)\s*\n", fs, flags=re.S)]
    order = [x for _, x in sorted((int(p), x) for p, x in re.findall(r'PGB\((\d+)\)[^\n]*Path="Main.0..(RES_Plant.\d+.):TRIP"', mp))]
    t, c = load(rec if os.path.isabs(rec) else os.path.join(runs, rec), "v2"); r = np.asarray(t) - 12
    for ch, v in zip(order, cl):
        if v[2][2:] == name: return r, np.asarray(c[ch + ":VDF"], float)[:len(r)], float(v[28])
    sys.exit(f"{name} not in {bld}")
R, V = [], []
for rb in sys.argv[2:]:
    r, v, trel = vdf_of(rb); keep = r > (R[-1][-1] if R else -99); R.append(r[keep]); V.append(v[keep])
    print(f"{rb}: r {r[keep][0]:.2f}-{r[keep][-1]:.2f}, build Trel {trel}")
r = np.concatenate(R); v = np.concatenate(V); dt = np.diff(r, prepend=r[0]); dt[dt <= 0] = 0
tg = float(os.environ.get("TARGET", "76.443")); tol = float(os.environ.get("TOL", "0.03"))
vlo, vhi = float(os.environ.get("VLO", "432.6")) / 400, float(os.environ.get("VHI", "437.3")) / 400
TT = [float(x) for x in os.environ.get("TT", "0.1,0.2,0.3,0.5,0.75,1.0,1.25,1.5,1.75,2.0,2.5,3.0").split(",")]
trel = float(os.environ.get("TRELV", trel))
y = np.empty_like(v); y[0] = v[0]
for k in range(1, len(v)): y[k] = y[k - 1] + (v[k] - y[k - 1]) * dt[k] / max(trel, 1e-4)
mx = lambda m: f"{y[m].max():.4f}" if m.any() else "-"   # S36 sec 13: a stage-C-only path has no r < 76 samples
print(f"VMF (Trel {trel}) max before r 55 {mx(r < 55)}, r 55-76 {mx((r >= 55) & (r < 76))}, r 76-{tg} {mx((r >= 76) & (r <= tg))}")
if os.environ.get("TRACE"):
    for x in [float(q) for q in os.environ["TRACE"].split(",")]:
        m = (r > x - 0.25) & (r <= x + 0.25); print(f"  r {x:6.2f}: VMF mean {y[m].mean():.4f} max {y[m].max():.4f} = {y[m].max() * 400:.1f} kV")
def first(vt, td):
    run = 0.0
    for k in range(len(r)):
        run = run + dt[k] if y[k] > vt else 0.0
        if run >= td - 1e-9: return r[k]
if os.environ.get("EVAL"):
    for q in os.environ["EVAL"].split(","):
        vt, td = (float(z) for z in q.split(":")); t1 = first(vt, td)
        print(f"  EVAL Vt1 {vt:.4f} ({vt * 400:.1f} kV) Tt1 {td:.2f}: first trip r {t1 if t1 is None else round(t1, 3)} (target {tg})")
    sys.exit(0)
ok = []
for vt in np.arange(vlo, vhi + 1e-9, 0.00025):
    for td in TT:
        t1 = first(vt, td)
        if t1 is not None and abs(t1 - tg) <= tol: ok.append((abs(t1 - tg), vt, td, t1))
ok.sort()
print(f"{len(ok)} settings in {vlo * 400:.1f}-{vhi * 400:.1f} kV trip within {tol * 1000:g} ms of r {tg}:")
for e, vt, td, t1 in ok[:20]: print(f"  Vt1 {vt:.5f} ({vt * 400:.1f} kV)  Tt1 {td:.2f}  trip r {t1:.3f}")
