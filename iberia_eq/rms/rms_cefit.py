r"""Fit the CE equivalent (ce_equiv.py) to the inter-area mode of [FR] Tables 4-12...4-16 (S30 sec 33).

usage: python iberia_eq\rms\rms_cefit.py C:\PSCAD_work\v4d [--xew 30 60 120 200] [--xinf 0 100 300] [--xiw 20] [--tset 12]
Targets ([FR] p.268-272, SOURCES sec 12.5): inter-area mode 0.20 Hz (base, damping 0.28 %), 0.18 Hz with the Spanish SG
inertia doubled (1.21 %), 0.17 Hz tripled (3.03 %).
Method: for each (X_EW, X_inf) the case is settled once (rms_sim, 12 s) and linearised (rms_modes.linearise). Inertia
enters only the speed rows (dw/dt = (Tm - Te/w) / 2H), so H_W, H_E and the Spanish x2 / x3 cases are applied by scaling
those rows: no new settle. The "inter-area mode" is the electromechanical mode in 0.1-0.45 Hz with the largest Iberian
speed participation (Iberia = all non-CE units). H_W, H_E are fitted (Nelder-Mead, log scale) to the three frequencies.
Prints per grid point the fitted H_W, H_E, frequencies, dampings and Iberian participation; writes rms_cefit.txt.
"""
import argparse, copy, os, sys
import numpy as np
from scipy.optimize import minimize
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from case_v2 import load_case
from ce_equiv import add_ce
from rms_sim import Sim
from rms_modes import linearise

ap = argparse.ArgumentParser(); ap.add_argument("work"); ap.add_argument("--xew", type=float, nargs="+", default=[30, 60, 120, 200])
ap.add_argument("--xinf", type=float, nargs="+", default=[0.0]); ap.add_argument("--xiw", type=float, default=20.0)
ap.add_argument("--tset", type=float, default=12.0); ap.add_argument("--hw0", type=float, default=4.0); ap.add_argument("--he0", type=float, default=4.0)
ap.add_argument("--S", type=float, default=50000.0)
ap.add_argument("--cex", nargs="*", default=[])          # extra add_ce settings, key=value (S30 sec 38: CE-West primary control etc.)
ap.add_argument("--tag", default="")
a = ap.parse_args()
FT = np.array([0.20, 0.18, 0.17]); out = []


def setup(xew, xinf):
    C = load_case(a.work); add_ce(C, **{**dict(S_W=a.S, S_E=a.S, H_W=a.hw0, H_E=a.he0, X_IW=a.xiw, X_EW=xew, X_inf=xinf),
                                       **{kv.split("=")[0]: float(kv.split("=")[1]) for kv in a.cex}})
    sm = Sim(C, 0.001); sm.run(a.tset); A, names, res = linearise(sm, sm.xf, sm.Vf, sm.tf)
    U = C["units"]; iw = [i for i, nm in enumerate(names) if nm.startswith("w[")]
    kind = np.array([u["kind"] for u in U]); H0 = np.array([u["H"] for u in U], float)
    spain = np.array([u["kind"] in ("unit", "pump") and u["bus"] not in ("PT-N", "PT-S", "PS-PT") and u["name"] != "Morocco" for u in U])
    return A, iw, kind, H0, spain, res


def mode(A, iw, kind, H0, H):
    A2 = A.copy(); A2[iw, :] *= (H0 / H)[:, None]
    lam, R = np.linalg.eig(A2); L = np.linalg.inv(R); best = None
    for k, l in enumerate(lam):
        f = l.imag / (2 * np.pi)
        if not (0.1 < f < 0.45): continue
        pw = np.abs(R[iw, k] * L[k, iw]); tot = np.abs(R[:, k] * L[k, :]).sum()
        if pw.sum() < 0.1 * tot: continue
        pib = pw[kind != "ce"].sum() / pw.sum()
        if best is None or pib > best[2]: best = (f, -l.real / abs(l) * 100, pib)
    return best or (np.nan, np.nan, 0.0)


for xinf in a.xinf:
    for xew in a.xew:
        A, iw, kind, H0, spain, res = setup(xew, xinf)
        iW, iE = list(kind).index("ce"), list(kind).index("ce") + 1
        def Hv(p, k=1.0):
            H = H0.copy(); H[iW], H[iE] = np.exp(np.clip(p, np.log(0.5), np.log(200.0)))   # bounded: 0.5-200 s on S each
            H[spain] *= k; return H
        def cost(p):
            fs = [mode(A, iw, kind, H0, Hv(p, k))[0] for k in (1, 2, 3)]
            return 1e3 if np.any(np.isnan(fs)) else float(np.sum(((np.array(fs) - FT) / 0.01) ** 2))
        best = None
        for p0 in ([np.log(a.hw0), np.log(a.he0)], [np.log(2 * a.hw0), np.log(a.he0)], [np.log(a.hw0), np.log(3 * a.he0)]):
            r = minimize(cost, p0, method="Nelder-Mead", options=dict(xatol=1e-3, fatol=1e-4, maxiter=300))
            if best is None or r.fun < best.fun: best = r
        ms = [mode(A, iw, kind, H0, Hv(best.x, k)) for k in (1, 2, 3)]
        hb = np.exp(np.clip(best.x, np.log(0.5), np.log(200.0)))
        line = (f"{a.tag} {' '.join(a.cex)} X_inf {xinf:5.0f} X_EW {xew:5.0f} ohm: H_W {hb[0]:6.2f} H_E {hb[1]:6.2f} s (S {a.S:.0f} MVA each); "
                f"cost {best.fun:.3f}; f {ms[0][0]:.3f}/{ms[1][0]:.3f}/{ms[2][0]:.3f} Hz (0.20/0.18/0.17); "
                f"damping {ms[0][1]:.2f}/{ms[1][1]:.2f}/{ms[2][1]:.2f} % (0.28/1.21/3.03); Iberian participation {ms[0][2]:.2f}; settle residual {res:.1e}")
        print(line, flush=True); out.append(line)
        open(os.path.join(HERE, "rms_cefit.txt"), "a", encoding="utf-8").write(f"{a.work} X_IW {a.xiw}: " + line + "\n")
