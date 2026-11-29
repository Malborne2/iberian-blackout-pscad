r"""Robust-margin sweep of the v5 design in the RMS twin (S31 sec 20): every local mode >= --zmin damped, gates kept.

usage: python iberia_eq\rms\rms_robust.py C:\PSCAD_work\v5c_q2 --kpss 20 30 40 --t1 0.3 0.391 0.5 --kpump -10 -20
                                          [--t2 0.02] [--ma-kpss 40]   (--t1 0 = phase-matched to the GEP for each T2; modes scored to 6 Hz) [--zmin 5] [--jobs 8] [--tag g1]
Why: S31 sec 19-20. The twin's sigma was off by up to 0.5/s from PSCAD on the 1 Hz nuclear mode, and the v5 design
(two q dampers) has local modes at 4.1 % (0.76 Hz nuclear group, 3.0 Hz G8, 2.9 Hz E3 VAL - G7). A design is accepted
for PSCAD only with every local mode (f > 0.5 Hz, CE machines not the first participant) >= zmin %, all modes stable,
and the inter-area gate kept (0.18-0.22 Hz, 0.3-3 %; owner: relax the trends, T1 + T5 gating).
Per grid point: rms_modes.py <case> --design v5 --eq locked with --uset on the 13 non-nuclear PSS units (Kpss, T1 = T3,
T2 = T4), Morocco (Kpss), and the pumps M1-M7 (Kpss, motor sign). Twin machine order follows the case (audit_twin.py).
Output: sweep/robust_<tag>.txt (one line per point, sorted: accepted first, then by the minimum local damping) and the
per-point mode files sweep/rob_<tag>_<n>.txt.
"""
import argparse, itertools, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__))
NN = ["G4 N thermal", "G5 N hydro", "G6 SW CCGT", "G7 E CCGT", "G8 PT conventional", "E1 N embedded NW", "E1 N embedded N",
      "E1 N embedded CYL", "E2 SW embedded SCE", "E2 SW embedded BAD", "E2 SW embedded WAN", "E3 E embedded VAL", "E3 E embedded CAT"]
PUMPS = [f"M{i}" for i in range(1, 8)]
# GEP phase of the CCGTs (rms_gep_v5.txt, as rms_pssfit.py): T1 for a given T2 so that the PSS net phase is about -10 deg
F = np.array([0.2, 0.3, 0.4, 0.55, 0.7]); GEP = (np.array([-42.5, -56.5, -71.8, -99.0, -122.4]) + np.array([-53.1, -66.9, -80.2, -100.9, -122.7])) / 2


def t1_for(t2):
    w = 2 * np.pi * F
    def ph(t1):
        s = 1j * w; return np.degrees(np.angle((s * 10 / (1 + s * 10)) * ((1 + s * t1) / (1 + s * t2)) ** 2))
    r = least_squares(lambda p: ph(np.exp(p[0])) + GEP + 10, [np.log(max(3 * t2, 0.2))], bounds=([np.log(t2)], [np.log(5)]))
    return float(np.exp(r.x[0]))

ap = argparse.ArgumentParser(); ap.add_argument("case")
ap.add_argument("--kpss", type=float, nargs="+", default=[20.0]); ap.add_argument("--t1", type=float, nargs="+", default=[0.391])
ap.add_argument("--t2", type=float, nargs="+", default=[0.02]); ap.add_argument("--kpump", type=float, nargs="+", default=[-10.0])
ap.add_argument("--ma-kpss", type=float, nargs="+", default=[40.0]); ap.add_argument("--ka", type=float, nargs="+", default=[0.0]); ap.add_argument("--zmin", type=float, default=5.0)
ap.add_argument("--design", default="v5"); ap.add_argument("--jobs", type=int, default=8); ap.add_argument("--tag", default="g1")
a = ap.parse_args()
ML = re.compile(r"^\s+([\d.]+)\s+(-?[\d.]+)\s+([-+][\d.]+)\s+(\S.*?):")


def score(txt):
    m = re.search(r"eigenvalues with positive real part: (\d+)", txt); npos = int(m.group(1)) if m else -1
    loc, ia = [], None
    for ln in txt.splitlines():
        r = ML.match(ln)
        if not r: continue
        f, z, first = float(r.group(1)), float(r.group(2)), r.group(4).strip()
        if 0.15 <= f <= 0.26 and first.startswith("CE-East") and ia is None: ia = (f, z)
        if f > 0.5 and not first.startswith("CE-"): loc.append((z, f, first))
    zl = min(loc) if loc else (float("nan"), 0, "")
    ok = npos == 0 and zl[0] >= a.zmin and ia is not None and 0.18 <= ia[0] <= 0.22 and 0.3 <= ia[1] <= 3.0
    return ok, npos, zl, ia


def run(n, kp, t1, t2, kpu, kma, ka=0.0):
    if t1 <= 0: t1 = round(t1_for(t2), 4)                       # --t1 0: phase-matched to the GEP for this T2
    us = [f"{u}={k}={v}" for u in NN for k, v in (("Kpss", kp), ("T1", t1), ("T3", t1), ("T2", t2), ("T4", t2))]
    us += [f"{u}=Kpss={kpu}" for u in PUMPS] + [f"Morocco=Kpss={kma}"]
    if ka > 0: us += [f"{u}=KA={ka}" for u in NN]                # exciter gain of the 13 PSS units (0 = as designed, 80)
    out = os.path.join(HERE, "sweep", f"rob_{a.tag}_{n}.txt")
    subprocess.run([sys.executable, os.path.join(HERE, "rms_modes.py"), a.case, "--design", a.design, "--eq", "locked", "--out", out, "--fmax", "6",
                    "--uset", *us], capture_output=True, text=True)
    txt = open(out, encoding="utf-8").read() if os.path.exists(out) else ""
    return (n, kp, t1, t2, kpu, kma, ka) + score(txt)


grid = list(itertools.product(a.kpss, a.t1, a.t2, a.kpump, a.ma_kpss, a.ka))
with ThreadPoolExecutor(a.jobs) as ex:
    res = list(ex.map(lambda p: run(p[0], *p[1]), enumerate(grid)))
res.sort(key=lambda r: (not r[7], -(r[9][0] if r[9][0] == r[9][0] else -1e9)))
with open(os.path.join(HERE, "sweep", f"robust_{a.tag}.txt"), "w", encoding="utf-8") as fo:
    hdr = f"case {a.case}, design {a.design}, zmin {a.zmin} %; columns: point Kpss T1 T2 Kpump KpssMA | accepted, n unstable, min local damping (f, first participant), inter-area f / damping"
    print(hdr); print(hdr, file=fo)
    for n, kp, t1, t2, kpu, kma, ka, ok, npos, zl, ia in res:
        s = (f"{n:3d} {kp:5.1f} {t1:5.3f} {t2:5.3f} {kpu:6.1f} {kma:5.1f} KA {ka:4.0f} | {'ACCEPT' if ok else '  --  '} unst {npos:2d}  "
             f"local min {zl[0]:6.2f} % at {zl[1]:.3f} Hz ({zl[2]})  IA {ia[0] if ia else float('nan'):.3f} Hz {ia[1] if ia else float('nan'):5.2f} %")
        print(s); print(s, file=fo)
