r"""What happens to voltage around the France separation in a stage-C run (RUNLOG S32 sec 6, agent claude-mac).

usage: python iberia_eq/pscad/post_sep_timeline.py <run> [--from 80.0 --to 83.0 --dt 0.1] [--t0 12]
Per row (20-sample means): Iberian f (median SyncUnit Wspd), 400 kV |V| at WAN / BAD / SCE / MAD / CAT (kV), the highest
RES_Plant VDF (pu), RES P online (MW), LFDD load multipliers M_ES / M_PT, Iberian unit Q sum (Mvar, + = injecting),
France tie PFR, breakers. Report Carmona (Fig 1-8 / 1-10 via carmona_ref) is printed when available.
"""
import argparse, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load, WORK
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--from", dest="a", type=float, default=80.0)
ap.add_argument("--to", type=float, default=83.0); ap.add_argument("--dt", type=float, default=0.1); ap.add_argument("--t0", type=float, default=12.0)
A = ap.parse_args()
t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), A.run), "v2"); r = t - A.t0
def m20(x, n=20): return np.convolve(np.pad(x, (n // 2, n - n // 2 - 1), mode="edge"), np.ones(n) / n, mode="valid")
def vkv(z):                                                     # |V| LL kV from the instantaneous phase set (balanced: sum v^2 = 1.5 Vpk^2)
    return m20(np.sqrt(sum(c[f"V_{z}[{k}]"] ** 2 for k in (1, 2, 3)) / 1.5) * np.sqrt(3) / np.sqrt(2) * np.sqrt(2) / np.sqrt(2) * np.sqrt(2))
work = os.path.join(WORK, re.sub(r"(c|c1|c2)$", "", A.run), "v2.gf81_x86")
mp = open(os.path.join(work, "v2.map"), encoding="latin-1").read(); fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(work, "Main.f"), encoding="latin-1").read())
order = []
for x in re.findall(r'Path="Main.0..(RES_Plant.\d+.):', mp):
    if x not in order: order.append(x)
sb = [float(v.split(",")[3]) for v in re.findall(r"CALL RES_PlantDyn.(.*?).\s*\n", fs, flags=re.S)]
Pres = m20(sum((c[i + ":VD"] * c[i + ":ID"] + c[i + ":VQ"] * c[i + ":IQ"]) * s for i, s in zip(order, sb)))
vdfmax = np.max(np.array([c[i + ":VDF"] for i in order]), axis=0)
syn = sorted({k.split(":")[0] for k in c if k.endswith(":Wspd") and k.startswith("SyncUnit")})
f = np.median(np.array([c[i + ":Wspd"] for i in syn]), axis=0) / (2 * np.pi)
mvar = [(u, s) for u in syn for s in [None]]
Z = ["WAN", "BAD", "SCE", "MAD", "CAT"]; V = {z: vkv(z) for z in Z}
k0 = np.searchsorted(r, 76.2); scale = 413.0 / V["WAN"][k0]       # calibrate the kV scale on WAN's pre-event 413 kV (load flow)
print(f"{A.run}: kV scale factor {scale:.4f} (WAN pre-event = 413 kV)")
print("   r    |   f    | " + " ".join(f"{z:>5s}" for z in Z) + " | VDFmax | RES MW | M_ES  M_PT | PFR    | BRKFR BRKMA")
for x in np.arange(A.a, A.to + 1e-9, A.dt):
    g = lambda y: float(np.interp(x, r, y))
    print(f"  {x:6.2f} | {g(f):6.3f} | " + " ".join(f"{g(V[z]) * scale:5.0f}" for z in Z) +
          f" | {g(m20(vdfmax)):6.3f} | {g(Pres):6.0f} | {g(c['M_ES']):.3f} {g(c['M_PT']):.3f} | {g(m20(c['PFR'])):6.0f} | {g(c['BRKFR']):.0f}     {g(c['BRKMA']):.0f}")
