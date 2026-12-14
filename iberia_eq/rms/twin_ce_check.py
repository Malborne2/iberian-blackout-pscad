r"""Inter-area mode of the full RMS twin for candidate CE equivalents (RUNLOG S34 sec 5, agent claude-main).

usage: python iberia_eq\rms\twin_ce_check.py [--cands "H_W:H_E:X_EW" ...] [--xiw 16]
Twin as in rms_cefit5.py (case v4b, design v5, the S31 sec 7 damping recipe), CE equivalent from params('v5') with the candidate
H_W / H_E (on S_W = S_E = 50 GVA, so KE = 50 x H GWs) and X_EW; linearised at the locked equilibrium. Prints every
electromechanical mode 0.05-1.0 Hz with Iberia's share of the speed participation (> 0.1 listed) and the one rms_cefit5 calls the
inter-area mode (0.12-0.30 Hz, largest Iberian share). Target ([FR] p.11; SOURCES sec 12.6): ~0.20 Hz, light damping, Iberia in it.
Candidates from iberia_eq/pscad/ce_modes*.py: the CE centre of inertia on Bassecourt needs KE_CE ~2.5-2.7 TWs.
"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from case_v2 import load_case
from ce_equiv import add_ce
from rms_sim import Sim
from rms_modes import linearise
from design import apply_design, locked_equilibrium, params
from rms_cefit5 import recipe
ap = argparse.ArgumentParser(); ap.add_argument("--cands", nargs="*", default=["5.84:4.2:65", "6.0:48.0:40", "6.0:40.0:40", "6.0:48.0:30",
                                                                                 "6.0:48.0:55", "8.0:46.0:40", "4.0:50.0:40"])
ap.add_argument("--xiw", type=float, default=16.0)
ap.add_argument("--gov", nargs="*", default=[], help="Kgov_W:Tgov_W:Kgov_E:Tgov_E sets (pu on 50 GVA, s); each runs every candidate (S34c sec 51)")
a = ap.parse_args()
P = params("v5")["ce"]; base = {k: v for k, v in P.items() if not k.startswith("_")}
for gs in (a.gov or [None]):
  gov = {} if gs is None else dict(zip(("Kgov_W", "Tgov_W", "Kgov_E", "Tgov_E"), map(float, gs.split(":"))))
  if gs: print("governors", gov)
  for cand in a.cands:
    hw, he, xew = (float(x) for x in cand.split(":"))
    C = load_case(r"C:\PSCAD_work\v4b"); ce = dict(base, H_W=hw, H_E=he, X_EW=xew, X_IW=a.xiw, **gov); add_ce(C, **ce)
    U = [u["name"] for u in C["units"]]; sm = Sim(C, 0.001); apply_design(sm, "v5"); recipe(sm, U)
    x, V, t = locked_equilibrium(sm, 12.0); A, names, res = linearise(sm, x, V, t)
    iw = [i for i, nm in enumerate(names) if nm.startswith("w[")]; kind = np.array([u["kind"] for u in C["units"]])
    lam, R = np.linalg.eig(A); L = np.linalg.inv(R); md = []
    for j, l in enumerate(lam):
        f = l.imag / 2 / np.pi
        if not (0.05 < f < 1.0): continue
        pw = np.abs(R[iw, j] * L[j, iw]); tot = np.abs(R[:, j] * L[j, :]).sum()
        if pw.sum() < 0.1 * tot: continue
        md.append((f, -l.real / abs(l) * 100, pw[kind != "ce"].sum() / pw.sum()))
    md.sort(); ia = max([m for m in md if 0.12 < m[0] < 0.30], key=lambda m: m[2], default=None)
    print(f"H_W {hw:5.2f} H_E {he:5.2f} (KE {50 * hw:5.0f} / {50 * he:5.0f} GWs) X_EW {xew:4.0f}: inter-area "
          + (f"{ia[0]:.3f} Hz, zeta {ia[1]:.2f} %, Iberia {ia[2]:.2f}" if ia else "none in 0.12-0.30 Hz")
          + " | all: " + "  ".join(f"{f:.3f}({z:.1f},{s:.2f})" for f, z, s in md if s > 0.1) + f" | max Re {lam.real.max():+.3f}", flush=True)
