r"""Can a two-machine CE equivalent give both the report's inter-area mode and CE's measured frequency response? (RUNLOG S34 sec 5,
agent claude-main). Offline, linear, seconds.

usage: python iberia_eq\pscad\ce_modes.py [--fig figs/ce_modes.png]
Chain Iberia (I) - X_IW - CE West (W) - X_EW - CE East (E), each a rigid mass (KE [GWs]); synchronizing coefficient of a link
K = V^2 / X cos(d0) [GW/rad] at V = 1 pu (400 kV). Primary response per mass: dPm = -R df / (1 + s Tg) [R GW/Hz], plus load self-regulation
D_L [GW/Hz] on the CE masses. Outputs per candidate:
  1 small-signal modes (frequency, damping, Iberia's share of the mode = |phi_I|^2 / sum |phi|^2 in kinetic-energy weighting);
  2 response of the CE masses (and their inertia-weighted centre, the 'Bassecourt' proxy) to the measured Iberian import change
    r 76-80.2 (Fig 4-91, report), compared with Bassecourt (Fig 1-10 f_CE), the slip-relevant quantity.
Targets: report inter-area mode ~0.2 Hz with Iberia at one end ([FR] p.11, SOURCES sec 12.6; 0.21 Hz 12:19-12:22); Bassecourt
-60 mHz by r 80.0. CE KE and primary response are the free parameters; FCR 3,000 MW at 200 mHz = 15 GW/Hz with full activation
in 30 s and load self-regulation ~1 %/Hz of ~300 GW are the CE standard values (EU SO GL 2017/1485 Annex V; [inf] for 1 %/Hz).
"""
import argparse, csv, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
ap = argparse.ArgumentParser(); ap.add_argument("--fig"); A = ap.parse_args()
F0 = 50.0; W0 = 2 * np.pi * F0
def ref(name, col):
    rows = list(csv.DictReader(open(os.path.join(ROOT, "data", f"targets_{name}.csv"), encoding="utf-8")))
    pts = sorted((float(r_["t_sim_s"]), float(r_[col])) for r_ in rows if r_.get(col) not in ("", None) and r_["t_sim_s"])
    return np.array([p[0] for p in pts]), np.array([p[1] for p in pts])
# candidates: name, KE_I, KE_W, KE_E [GWs], X_IW [ohm incl. Iberian internal ~20 + tie/CE 16], X_EW [ohm], d0 [deg] across the
# tie, R_W, R_E [GW/Hz], Tg [s], DL_W, DL_E [GW/Hz]; current = the build (CEW 50 GVA H 5.84, CEE 50 GVA H 4.2; Kgov 40 / 3 pu on 50 GVA
# -> 40 GW/Hz / 3 GW/Hz but capped at 6 % = 3 GW (CEW saturates at ~1 GW in c4t, S34 sec 3), Tgov 8 s in the twin)
KEI = 118.0
C = [("current (twin fit)", KEI, 292, 210, 36, 65, 30, 40, 3, 8.0, 0, 0),
     ("KE x5, same X", KEI, 1250, 1250, 36, 65, 30, 7.5, 7.5, 8.0, 1.5, 1.5),
     ("KE 2.5 TWs, X_EW 300", KEI, 1250, 1250, 36, 300, 30, 7.5, 7.5, 8.0, 1.5, 1.5),
     ("KE 2.5 TWs W-heavy, X_EW 200", KEI, 900, 1600, 36, 200, 30, 7.5, 7.5, 8.0, 1.5, 1.5),
     ("KE 2.5 TWs, Iberia in W, X_EW 400", KEI, 600, 1900, 36, 400, 30, 7.5, 7.5, 8.0, 1.5, 1.5)]
def model(KI, KW, KE, XIW, XEW, d0, RW, RE, Tg, DLW, DLE):
    """state x = [dI, dW, dE (rad), wI, wW, wE (Hz dev), gW, gE (GW)]; returns A, B (input = power taken OUT of W at the border, i.e.
    the Iberian import; I gets it in), M"""
    V2 = 400.0 ** 2 / 1000.0                                      # kV^2 -> GW ohm
    k1 = V2 / XIW * np.cos(np.radians(d0)); k2 = V2 / XEW
    M = np.array([2 * KI / F0, 2 * KW / F0, 2 * KE / F0])       # GW per (Hz/s)
    Am = np.zeros((8, 8)); B = np.zeros((8, 1))
    for i in range(3): Am[i, 3 + i] = 2 * np.pi                  # d delta / dt = 2 pi df
    # P flows: I -> W: k1 (dI - dW); W -> E: k2 (dW - dE)
    Am[3, 0] = -k1 / M[0]; Am[3, 1] = k1 / M[0]
    Am[4, 0] = k1 / M[1]; Am[4, 1] = (-k1 - k2) / M[1]; Am[4, 2] = k2 / M[1]
    Am[5, 1] = k2 / M[2]; Am[5, 2] = -k2 / M[2]
    Am[4, 4] -= DLW / M[1]; Am[5, 5] -= DLE / M[2]
    Am[4, 6] = 1 / M[1]; Am[5, 7] = 1 / M[2]                      # governor power into W, E
    Am[6, 4] = -RW / Tg; Am[6, 6] = -1 / Tg; Am[7, 5] = -RE / Tg; Am[7, 7] = -1 / Tg
    return Am, M
rx, ry = ref("fig4-91", "P_pmu_MW"); cx, cy = ref("fig1-10", "f_CE_Hz")
t = np.arange(76.0, 80.2, 0.005)
imp = -(np.interp(t, rx, ry) - np.interp(76.0, rx, ry)) / 1000.0   # Iberian import rise [GW] (export > 0 in Fig 4-91)
bas = np.interp(t, cx, cy) - np.interp(76.0, cx, cy)
print(f"report: import rise {imp[np.searchsorted(t, 79.6)]:+.2f} GW at r 79.6; Bassecourt {1000 * bas[np.searchsorted(t, 80.0)]:+.0f} mHz at r 80.0")
print(f"{'candidate':36s} | modes f Hz (zeta %, Iberia share)                         | CE COI / W / E mHz at r 80.0 | rms vs Bassecourt mHz")
res = []
for nm, KI, KW, KE, XIW, XEW, d0, RW, RE, Tg, DLW, DLE in C:
    Am, M = model(KI, KW, KE, XIW, XEW, d0, RW, RE, Tg, DLW, DLE)
    lam, vec = np.linalg.eig(Am); md = []
    for l, v in zip(lam, vec.T):
        if l.imag > 0.05 * 2 * np.pi:
            ph = v[3:6]; e = np.abs(ph) ** 2 * M; md.append((l.imag / (2 * np.pi), -l.real / abs(l) * 100, e[0] / e.sum()))
    md.sort()
    # forced response: the CE side loses the import out of W (power flows W -> I); here drive with the measured import as a power
    # step out of W and into I is NOT used: I's own frequency is not modelled (it is Iberia's job); only CE responds to the
    # measured export, i.e. the tie is cut and the measured import is a load on W (the slip-phase question is CE's response)
    x = np.zeros(8); out = []
    Am2 = Am.copy(); Am2[3, :] = 0; Am2[4, 0] = 0; Am2[4, 1] += 1e-12; Am2[4, 1] = -k if (k := 0) else Am2[4, 1]
    V2 = 400.0 ** 2 / 1000.0; k1 = V2 / XIW * np.cos(np.radians(d0))
    Am2[4, 1] += k1 / M[1]                                       # remove the I-W link from W's row
    for j in range(len(t)):
        u = np.zeros(8); u[4] = -imp[j] / M[1]
        if j: x = x + (t[j] - t[j - 1]) * (Am2 @ x + u)
        out.append(x.copy())
    out = np.array(out); fW, fE = out[:, 4], out[:, 5]; coi = (KW * fW + KE * fE) / (KW + KE)
    k8 = np.searchsorted(t, 80.0); m = t >= 76.5
    rms = 1000 * np.sqrt(np.mean((coi[m] - bas[m]) ** 2))
    print(f"{nm:36s} | " + "  ".join(f"{f:.3f} ({z:.1f}, {s:.2f})" for f, z, s in md) + f" | {1000 * coi[k8]:+5.0f} / {1000 * fW[k8]:+5.0f} / {1000 * fE[k8]:+5.0f} | {rms:5.1f}")
    res.append((nm, coi, fW))
if A.fig:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(9, 4.8)); ax.plot(t, 1000 * bas, "k", lw=2, label="report: Bassecourt (Fig 1-10), change since r 76")
    for nm, coi, fW in res: ax.plot(t, 1000 * coi, lw=1.3, label=f"{nm}: CE centre of inertia")
    ax.set_xlabel("report time r [s]"); ax.set_ylabel("CE frequency change [mHz]"); ax.grid(alpha=0.3); ax.legend(fontsize=7.5)
    ax.set_title("CE response to the measured Iberian import (Fig 4-91): CE equivalents vs Bassecourt")
    fig.tight_layout(); fig.savefig(A.fig, dpi=110); print("figure", A.fig)
