r"""CE equivalent refit under the v5 damping set (S31 sec 10): frequencies, base damping and full stability together.

usage: python iberia_eq\rms\rms_cefit5.py --xew 120 --xiw 14 --kgw 15 --tgw 8 --kpw 0 [--tag t] [--h0 2.0 4.8]
One grid point: v5 design (RES power control, POD 0, R-L loads, CE equivalent with these X_EW / X_IW, CE-West governor
Kgov_W / Tgov and PSS gain Kpss_W) plus the damping RECIPE of S31 sec 7:
  PSS1A Kpss 20, 0.391 / 0.020 s on the 13 non-nuclear Iberian units; Morocco Kpss 40, 0.262 / 0.020 s;
  pumps M1-M7 Kpss -10 (motor sign), 0.391 / 0.020 s; nuclear G1-G3 exciter KA 10, TA 1.0 s (no PSS, [FR] p.270);
  E2 SW embedded WAN exciter KF 0.06.
Settled at the exact locked equilibrium (design.locked_equilibrium), linearised once; H_W, H_E and the Spanish x2 / x3
cases by scaling the speed rows (inertia enters nowhere else). Fit (Nelder-Mead on log H) of:
  100 |f - target| for x1 / x2 / x3 (0.20 / 0.18 / 0.17 Hz) + 0.5 |zeta_1 - 0.28| + 50 max(0, max Re(lambda)) per case.
The inter-area mode = 0.12-0.30 Hz electromechanical mode with the largest Iberian speed participation.
Appends one line to iberia_eq/rms/rms_cefit5.txt.
"""
import argparse, os, sys
import numpy as np
from scipy.optimize import minimize
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from case_v2 import load_case
from ce_equiv import add_ce
from rms_sim import Sim
from rms_modes import linearise
from design import apply_design, locked_equilibrium, params

NN = ["G4 N thermal", "G5 N hydro", "G6 SW CCGT", "G7 E CCGT", "G8 PT conventional", "E1 N embedded NW", "E1 N embedded N",
      "E1 N embedded CYL", "E2 SW embedded SCE", "E2 SW embedded BAD", "E2 SW embedded WAN", "E3 E embedded VAL", "E3 E embedded CAT"]
NUC = ["G1 Almaraz II", "G2 Cat nuclear A", "G3 Cat nuclear B"]; PUMP = [f"M{i}" for i in range(1, 8)]


def recipe(sm, U, kpw=0.0):
    def pss(nm, k, t1, t2):
        i = U.index(nm); sm.Kpss[i], sm.T1[i], sm.T2[i], sm.T3[i], sm.T4[i] = k, t1, t2, t1, t2
    for nm in NN: pss(nm, 20.0, 0.391, 0.020)
    pss("Morocco", 40.0, 0.262, 0.020)
    for nm in PUMP: pss(nm, -10.0, 0.391, 0.020)
    for nm in NUC: i = U.index(nm); sm.KA[i], sm.TA[i] = 10.0, 1.0
    sm.KF[U.index("E2 SW embedded WAN")] = 0.06
    if kpw: pss("CE-West", kpw, 0.391, 0.020)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--xew", type=float, default=120); ap.add_argument("--xiw", type=float, default=14)
    ap.add_argument("--kgw", type=float, default=15); ap.add_argument("--tgw", type=float, default=8); ap.add_argument("--kpw", type=float, default=0)
    ap.add_argument("--h0", type=float, nargs=2, default=[2.0, 4.8]); ap.add_argument("--tag", default=""); a = ap.parse_args()
    C = load_case(r"C:\PSCAD_work\v4b"); P = params("v5")["ce"]
    ce = {k: v for k, v in P.items() if not k.startswith("_")}; ce.update(X_EW=a.xew, X_IW=a.xiw, Kgov_W=a.kgw, H_W=a.h0[0], H_E=a.h0[1])
    add_ce(C, **ce); U = [u["name"] for u in C["units"]]
    for u in C["units"]:
        if u["name"] == "CE-West": u["Tgov"] = a.tgw
    sm = Sim(C, 0.001); apply_design(sm, "v5"); sm.Tgov[U.index("CE-West")] = a.tgw; recipe(sm, U, a.kpw)
    x, V, t = locked_equilibrium(sm, 12.0); A, names, res = linearise(sm, x, V, t)
    iw = [i for i, nm in enumerate(names) if nm.startswith("w[")]; kind = np.array([u["kind"] for u in C["units"]])
    H0 = sm.H.copy(); iW, iE = U.index("CE-West"), U.index("CE-East")
    spain = np.array([u["kind"] in ("unit", "pump") and u["bus"] not in ("PT-N", "PT-S", "PS-PT") and u["name"] != "Morocco" for u in C["units"]])

    def ev(p, k):
        H = H0.copy(); H[iW], H[iE] = np.exp(np.clip(p, np.log(0.3), np.log(300))); H[spain] *= k
        A2 = A.copy(); A2[iw, :] *= (H0 / H)[:, None]; lam, R = np.linalg.eig(A2); L = np.linalg.inv(R); best = None
        for j, l in enumerate(lam):
            f = l.imag / 2 / np.pi
            if not (0.12 < f < 0.30): continue
            pw = np.abs(R[iw, j] * L[j, iw]); tot = np.abs(R[:, j] * L[j, :]).sum()
            if pw.sum() < 0.1 * tot: continue
            pib = pw[kind != "ce"].sum() / pw.sum()
            if best is None or pib > best[2]: best = (f, -l.real / abs(l) * 100, pib)
        return (best or (np.nan, np.nan, 0)), lam.real.max()

    FT = (0.20, 0.18, 0.17)
    def cost(p):
        c = 0.0
        for k, ft in zip((1, 2, 3), FT):
            (f, z, _), mr = ev(p, k)
            if np.isnan(f): return 1e3
            c += 100 * abs(f - ft) + 50 * max(0.0, mr) + (0.5 * abs(z - 0.28) if k == 1 else 0.0)
        return c
    best = None
    for p0 in ([np.log(a.h0[0]), np.log(a.h0[1])], [np.log(4), np.log(10)], [np.log(1), np.log(3)]):
        r = minimize(cost, p0, method="Nelder-Mead", options=dict(xatol=1e-3, fatol=1e-4, maxiter=300))
        if best is None or r.fun < best.fun: best = r
    hb = np.exp(np.clip(best.x, np.log(0.3), np.log(300))); out = []
    for k in (1, 2, 3):
        (f, z, pib), mr = ev(best.x, k); out.append(f"x{k}: {f:.3f} Hz {z:.2f} % (Ib part {pib:.2f}, max Re {mr:+.3f})")
    line = (f"{a.tag} X_EW {a.xew:g} X_IW {a.xiw:g} Kgov_W {a.kgw:g} Tgov_W {a.tgw:g} Kpss_W {a.kpw:g}: H_W {hb[0]:.2f} H_E {hb[1]:.2f}; "
            f"cost {best.fun:.2f}; " + "; ".join(out) + f"; settle residual {res:.1e}")
    print(line); open(os.path.join(HERE, "rms_cefit5.txt"), "a", encoding="utf-8").write(line + "\n")
