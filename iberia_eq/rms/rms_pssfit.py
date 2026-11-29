r"""PSS fit of the v5 design (S30 sec 45): gain, lead-lag, unit set, Morocco exciter gain; stability first.

usage: python iberia_eq\rms\rms_pssfit.py --kpss 5 8 12 --t2 0.05 0.1 0.2 --sets nn nnm --ma-ka 80 20 [--h 1] [--tag g1]
Per grid point rms_modes.py (v5, exact locked equilibrium) with PSS1A on the unit set: washout 10 s, two equal
lead-lag stages T1/T2, T1 fitted for the given T2 to the v5 GEP phase of the CCGTs (rms_gep_v5.txt: G6 / G7 mean at
0.2-0.7 Hz) so that the net phase is about -10 deg. Sets: nn = all non-nuclear Iberian generators; nnm = nn + Morocco.
Parsed: eigenvalues with positive real part; inter-area mode (0.15-0.26 Hz, CE first or second participant); the
0.40-0.65 Hz mode with Morocco among the first two participants; minimum damping of the listed modes.
Score (only for fully stable points): |zeta_IA - 0.28| + 100 |f_IA - 0.20|. Output: rms_pssfit_<tag>.txt, sorted.
"""
import argparse, itertools, os, re, subprocess, sys, time
import numpy as np
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..", "..")
NN = ["G4 N thermal", "G5 N hydro", "G6 SW CCGT", "G7 E CCGT", "G8 PT conventional", "E1 N embedded NW", "E1 N embedded N",
      "E1 N embedded CYL", "E2 SW embedded SCE", "E2 SW embedded BAD", "E2 SW embedded WAN", "E3 E embedded VAL", "E3 E embedded CAT"]
SETS = {"nn": NN, "nnm": NN + ["Morocco"], "ccgt": ["G6 SW CCGT", "G7 E CCGT"]}
F = np.array([0.2, 0.3, 0.4, 0.55, 0.7]); GEP = (np.array([-42.5, -56.5, -71.8, -99.0, -122.4]) + np.array([-53.1, -66.9, -80.2, -100.9, -122.7])) / 2


def t1_for(t2, tlp=0.0):
    w = 2 * np.pi * F
    def ph(t1):
        s = 1j * w; return np.degrees(np.angle((s * 10 / (1 + s * 10)) * ((1 + s * t1) / (1 + s * t2)) ** 2 / (1 + s * tlp) ** 2))
    r = least_squares(lambda p: ph(np.exp(p[0])) + GEP + 10, [np.log(max(3 * t2, 0.2))], bounds=([np.log(t2)], [np.log(5)]))
    return float(np.exp(r.x[0]))


ap = argparse.ArgumentParser(); ap.add_argument("--kpss", nargs="+", type=float, default=[5, 8, 12]); ap.add_argument("--t2", nargs="+", type=float, default=[0.05, 0.1, 0.2])
ap.add_argument("--sets", nargs="+", default=["nn", "nnm"]); ap.add_argument("--ma-ka", nargs="+", type=float, default=[80, 20])
ap.add_argument("--h", type=float, default=1.0); ap.add_argument("--tlp", nargs="+", type=float, default=[0.0]); ap.add_argument("--jobs", type=int, default=12); ap.add_argument("--tag", default="g1")
ap.add_argument("--extra", nargs="*", default=[])                       # extra rms_modes arguments, e.g. --ce P_t=700
a = ap.parse_args(); env = dict(os.environ, OMP_NUM_THREADS="2", OPENBLAS_NUM_THREADS="2", MKL_NUM_THREADS="2")
procs, outs = [], {}
for k, t2, st, mka, tlp in itertools.product(a.kpss, a.t2, a.sets, a.ma_ka, a.tlp):
    t1 = t1_for(t2, tlp); key = (k, t2, round(t1, 3), st, mka, tlp)
    out = os.path.join(HERE, "sweep", f"pf_{a.tag}_k{k:g}_t2{t2:g}_{st}_ma{mka:g}_lp{tlp:g}_h{a.h:g}.txt"); outs[key] = out
    if os.path.exists(out): continue
    cmd = [sys.executable, os.path.join(HERE, "rms_modes.py"), r"C:\PSCAD_work\v4b", "--design", "v5", "--eq", "locked", "--tset", "12", "--fmax", "3",
           "--pssunits", *SETS[st], "--pssp", f"Kpss={k:g}", f"T1={t1:.4f}", f"T2={t2:g}", f"T3={t1:.4f}", f"T4={t2:g}", f"TLP={tlp:g}",
           "--uset", f"Morocco=KA={mka:g}", "--hscale", f"{a.h:g}", *a.extra, "--out", out]
    while len([p for p in procs if p.poll() is None]) >= a.jobs: time.sleep(2)
    procs.append(subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
for p in procs: p.wait()
rows = []
for key, out in outs.items():
    try: txt = open(out, encoding="utf-8").read()
    except FileNotFoundError: continue
    nun = int(re.search(r"positive real part: (\d+)", txt).group(1)); un = re.search(r"positive real part: \d+(.*)", txt).group(1)[:60]
    ms = []
    for l in txt.splitlines():
        m = re.match(r"\s+(\d\.\d+)\s+(-?[\d.]+)\s+[-+][\d.]+\s+(.*)", l)
        if m: ms.append((float(m.group(1)), float(m.group(2)), [p.split(":")[0].strip() for p in m.group(3).split(",")[:2]]))
    ia = [m for m in ms if 0.15 < m[0] < 0.26 and any(p.startswith("CE-") for p in m[2])]
    mo = [m for m in ms if 0.40 < m[0] < 0.65 and "Morocco" in m[2]]
    zmin = min((m[1] for m in ms), default=np.nan)
    fi, zi = (ia[0][0], ia[0][1]) if ia else (np.nan, np.nan); fm, zm = (mo[0][0], mo[0][1]) if mo else (np.nan, np.nan)
    sc = abs(zi - 0.28) + 100 * abs(fi - 0.20) if nun == 0 else 1e6 + nun
    rows.append((sc, f"Kpss {key[0]:g} T1 {key[2]:.3f} T2 {key[1]:g} TLP {key[5]:g} set {key[3]} Morocco KA {key[4]:g}: unstable {nun}{un if nun else ''}; "
                     f"IA {fi:.3f} Hz {zi:.2f} %; Morocco mode {fm:.3f} Hz {zm:.2f} %; min {zmin:.2f} %; score {sc:.2f}"))
rows.sort(); txt = "\n".join(r for _, r in rows); print(txt)
open(os.path.join(HERE, f"rms_pssfit_{a.tag}.txt"), "w", encoding="utf-8").write(txt + "\n")
