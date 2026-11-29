r"""Eigenvalue sensitivities of one mode in the v5 design at its exact equilibrium (S30 sec 46; root-cause method of sec 42).

usage: python iberia_eq\rms\rms_sens.py --ref 0.47 [--base-pss nnm:8] --p "Morocco.H" --scale 1.1 [--tag t]
Settles the v5 case with locked rotors (design.locked_equilibrium), applies the base PSS (unit set : Kpss, lead-lag of
v5_params.json), applies ONE perturbation, linearises, and reports the eigenvalue nearest to the base mode (frequency
--ref Hz, the most unstable mode near it when no --p is given). Perturbations --p:
  <unit>.<param>    one unit's parameter (H, KA, TA, KF, Kgov, Xd1, Kpss, ...) scaled by --scale
  all.<param>       all Iberian (non-CE, non-pump) units
  ce.<param>        both CE machines
  branch:<A>:<B>    the network branch between buses A and B: its series admittance divided by --scale (X x scale)
Appends to iberia_eq/rms/rms_sens.txt: perturbation, eigenvalue, d(sigma), d(f).
"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from case_v2 import load_case
from rms_sim import Sim
from rms_modes import linearise
from design import apply_design_case, apply_design, locked_equilibrium, params

NN = ["G4 N thermal", "G5 N hydro", "G6 SW CCGT", "G7 E CCGT", "G8 PT conventional", "E1 N embedded NW", "E1 N embedded N",
      "E1 N embedded CYL", "E2 SW embedded SCE", "E2 SW embedded BAD", "E2 SW embedded WAN", "E3 E embedded VAL", "E3 E embedded CAT"]
ap = argparse.ArgumentParser(); ap.add_argument("--ref", type=float, default=0.47); ap.add_argument("--base-pss", default="nnm:8")
ap.add_argument("--p"); ap.add_argument("--scale", type=float, default=1.1); ap.add_argument("--tag", default=""); a = ap.parse_args()
C = load_case(r"C:\PSCAD_work\v4b"); apply_design_case(C, "v5")
if a.p and a.p.startswith("branch:"):
    _, A_, B_ = a.p.split(":"); i, j = C["ix"][A_], C["ix"][B_]; y = -C["Y"][i, j]; dy = y / a.scale - y
    C["Y"][i, i] += dy; C["Y"][j, j] += dy; C["Y"][i, j] -= dy; C["Y"][j, i] -= dy
sm = Sim(C, 0.001); apply_design(sm, "v5"); U = [u["name"] for u in C["units"]]
if a.base_pss != "none":                                                       # "none": the design's own unit_params (S31 sec 11)
    st, kp = a.base_pss.split(":"); units = NN + (["Morocco"] if st == "nnm" else [])
    for nm in units: sm.Kpss[U.index(nm)] = float(kp)
if a.p and not a.p.startswith("branch:"):
    who, par = a.p.split("."); arr = getattr(sm, par)
    idx = ([U.index(who)] if who in U else [i for i, u in enumerate(C["units"]) if (u["kind"] == "ce") == (who == "ce") and u["kind"] != "pump"])
    for i in idx: arr[i] = arr[i] * a.scale if arr[i] != 0 else a.scale - 1.0   # a zero parameter (e.g. Kpss) is set to scale-1
x, V, t = locked_equilibrium(sm, 12.0)
A, names, res = linearise(sm, x, V, t)
lam = np.linalg.eigvals(A); cand = [l for l in lam if l.imag > 0 and abs(l.imag / 2 / np.pi - a.ref) < 0.12]
l = max(cand, key=lambda z: z.real) if cand else complex(np.nan, np.nan)
line = f"{a.tag} base PSS {a.base_pss} | {a.p or 'BASE'} x{a.scale:g}: {l.real:+.4f}{l.imag:+.3f}j ({l.imag / 2 / np.pi:.3f} Hz, {-l.real / abs(l) * 100:.2f} %); residual {res:.1e}"
print(line); open(os.path.join(HERE, "rms_sens.txt"), "a", encoding="utf-8").write(line + "\n")
