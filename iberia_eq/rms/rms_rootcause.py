r"""Root cause of the inter-area instability with power-controlled RES (S30 sec 42). Analysis only, no model change.

usage: python iberia_eq\rms\rms_rootcause.py C:\PSCAD_work\v4b [--param NAME --scale 1.1] [--kpod 0.4] [--tag t]
1. Settle the as-built case (constant-current RES, PSCAD behaviour) to 12 s.
2. Turn that state into an exact equilibrium of the power-loop RES (rms_sim RES_PL): same currents and powers;
   Pref factor rf -> ID * |V| (so Pref / VDF = ID), IDs = ID, VDFr = |V|, PLAG = P.
3. Linearise both laws at that state. For the power-loop law: the eigenvalues with positive real part, and for the
   dominant one the participation factors grouped by state type (rotor, flux, exciter, Q loop, governor, RES, load).
4. With --param: scale that unit parameter (all Iberian units: KA, KF, TF, Kiq, Kdrp, XC, Kgov, H, Td01, ...) or a
   Sim attribute (KPOD, TC, TVDF) by --scale (for eal / ebe, the load exponents, --scale is the new value) and report the tracked eigenvalue (nearest to the unscaled one).
Output: one line appended to iberia_eq/rms/rms_rootcause.txt per run (+ the participation table for the base run).
"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from case_v2 import load_case
from rms_sim import Sim
from rms_modes import linearise

ap = argparse.ArgumentParser(); ap.add_argument("work"); ap.add_argument("--param"); ap.add_argument("--scale", type=float, default=1.1)
ap.add_argument("--kpod", type=float, default=0.4); ap.add_argument("--pss", type=float, help="Kpss on all non-nuclear Iberian generators (sec 42)"); ap.add_argument("--tag", default=""); ap.add_argument("--ref", type=complex)
a = ap.parse_args()
C = load_case(a.work); sm = Sim(C, 0.001); sm.KPOD = a.kpod; sm.run(12.0)
x, V, t = {k: v.copy() for k, v in sm.xf.items()}, sm.Vf, sm.tf
Vr = np.abs(V[sm.rb]); idr = sm.resid(sm.iref(t), x["PL"], Vr)               # constant-current equilibrium current
A_cc, names, res_cc = linearise(sm, x, V, t)
# power-loop equilibrium at the same operating point
sm.RES_PL = True; sm.rf = idr * Vr / sm.rfac                                    # Pref / VDF = ID
x["IDs"], x["VDFr"], x["PL"] = idr.copy(), Vr.copy(), Vr * idr
if a.param:
    if a.param in ("eal", "ebe"):                                               # load exponents: --scale is the new VALUE (2 = constant Z)
        setattr(sm, a.param, np.full_like(getattr(sm, a.param), a.scale))
    elif hasattr(sm, a.param) and not isinstance(getattr(sm, a.param), np.ndarray):
        setattr(sm, a.param, getattr(sm, a.param) * a.scale)
    else:
        arr = getattr(sm, a.param); ib = np.array([u["kind"] in ("unit",) for u in C["units"]])
        arr[ib] = arr[ib] * a.scale
if a.pss is not None:
    for i, u in enumerate(C["units"]):
        if u["kind"] == "unit" and not u["name"].startswith(("G1", "G2", "G3", "Morocco")): sm.Kpss[i] = a.pss
    sm.T1[:] = sm.T2[:] = sm.T3[:] = sm.T4[:] = 0.05                       # no phase compensation
A, names, res = linearise(sm, x, V, t)
lam, R = np.linalg.eig(A); L = np.linalg.inv(R)
un = [(l, k) for k, l in enumerate(lam) if l.real > 1e-6 and l.imag > 0]
lam_cc = np.linalg.eigvals(A_cc); cc_un = [l for l in lam_cc if l.real > 1e-6]
if a.ref is not None:
    k = int(np.argmin(np.abs(lam - a.ref))); l = lam[k]
    line = f"{a.param} x{a.scale:g}{'' if a.pss is None else f' PSS {a.pss:g}'}: tracked {l.real:+.4f}{l.imag:+.3f}j (ref {a.ref.real:+.4f}{a.ref.imag:+.3f}j) d(sigma) {l.real - a.ref.real:+.4f}"
    print(line); open(os.path.join(HERE, "rms_rootcause.txt"), "a", encoding="utf-8").write(line + "\n"); sys.exit()
out = [f"== base {a.tag}: KPOD {a.kpod}; constant-current law: {len(cc_un)} unstable (residual {res_cc:.1e}); power-loop law at the same"
       f" state: residual {res:.1e}; unstable: " + ", ".join(f"{l.real:+.4f}{l.imag:+.3f}j ({l.imag / 2 / np.pi:.3f} Hz)" for l, k in un)]
GROUP = {"d": "rotor angle", "w": "rotor speed", "Eqp": "field flux E'q", "Edp": "q-axis transient E'd", "Eqpp": "damper E''q",
         "Edpp": "damper E''d", "VA": "AVR amplifier", "VE": "exciter", "XF": "AVR rate feedback", "DVR": "outer Q loop",
         "PMf": "P measurement", "DPG": "governor", "IDs": "RES current", "VDFr": "RES V filter", "PL": "RES POD lag",
         "VF": "load V filter", "THF": "load f filter", "PW": "PSS", "P1": "PSS", "P2": "PSS"}
U = [u["name"] for u in C["units"]]
for l, k in sorted(un, key=lambda z: -z[0].real)[:2]:
    pf = np.abs(R[:, k] * L[k, :]); pf /= pf.sum(); g = {}
    for i, nm in enumerate(names): g[GROUP.get(nm.split("[")[0], nm)] = g.get(GROUP.get(nm.split("[")[0], nm), 0) + pf[i]
    out.append(f"   mode {l.real:+.4f}{l.imag:+.3f}j ({l.imag / 2 / np.pi:.3f} Hz): participation by state group: " +
               ", ".join(f"{kk} {v:.2f}" for kk, v in sorted(g.items(), key=lambda z: -z[1]) if v > 0.01))
    ex = [(pf[i], nm) for i, nm in enumerate(names) if nm.split("[")[0] in ("VA", "VE", "XF", "Eqp", "DVR")]
    top = sorted(ex, reverse=True)[:6]
    out.append("     largest exciter/field states: " + ", ".join(f"{nm.split('[')[0]} {U[int(nm.split('[')[1][:-1])]} {v:.3f}" for v, nm in top))
txt = "\n".join(out); print(txt); open(os.path.join(HERE, "rms_rootcause.txt"), "a", encoding="utf-8").write(txt + "\n")
