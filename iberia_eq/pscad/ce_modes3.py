r"""Chain study with three CE masses (RUNLOG S34 sec 5, agent claude-main): Iberia - X0 - West (France) - X1 - Centre - X2 - East.

usage: python iberia_eq\pscad\ce_modes3.py
Same method as ce_modes.py (rigid masses, K = V^2 / X, primary response R / (1 + s Tg) and load self-regulation on the CE masses),
generalised to a chain of N masses. Reports the small-signal modes (frequency, damping, Iberia's kinetic-energy share) and the
response of the West (border) mass and of the CE centre of inertia to the measured Iberian import r 76-80.2 (Fig 4-91) vs Bassecourt
(Fig 1-10). Question: is there a 3-mass CE with (a) a ~0.2 Hz mode in which Iberia takes part (report 12:19-12:22 E-C-W mode),
(b) CE centre of inertia on Bassecourt, (c) a border mass that sags no more than the CE centre (slip rate)?
"""
import csv, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); F0 = 50.0
def ref(name, col):
    rows = list(csv.DictReader(open(os.path.join(ROOT, "data", f"targets_{name}.csv"), encoding="utf-8")))
    pts = sorted((float(r_["t_sim_s"]), float(r_[col])) for r_ in rows if r_.get(col) not in ("", None) and r_["t_sim_s"])
    return np.array([p[0] for p in pts]), np.array([p[1] for p in pts])
def chain(KE, X, R, DL, Tg=8.0, d0=30.0):
    n = len(KE); V2 = 160.0; K = [V2 / x * (np.cos(np.radians(d0)) if j == 0 else 1.0) for j, x in enumerate(X)]
    M = 2 * np.array(KE) / F0; N = 3 * n; A = np.zeros((N, N))
    for i in range(n): A[i, n + i] = 2 * np.pi
    for j, k in enumerate(K):                                    # link j between masses j and j+1
        a, b = j, j + 1
        A[n + a, a] -= k / M[a]; A[n + a, b] += k / M[a]; A[n + b, b] -= k / M[b]; A[n + b, a] += k / M[b]
    for i in range(n):
        A[n + i, n + i] -= DL[i] / M[i]; A[n + i, 2 * n + i] = 1 / M[i]
        A[2 * n + i, n + i] = -R[i] / Tg; A[2 * n + i, 2 * n + i] = -1 / Tg
    return A, M, K
rx, ry = ref("fig4-91", "P_pmu_MW"); cx, cy = ref("fig1-10", "f_CE_Hz")
t = np.arange(76.0, 80.2, 0.005); imp = -(np.interp(t, rx, ry) - np.interp(76.0, rx, ry)) / 1000.0
bas = np.interp(t, cx, cy) - np.interp(76.0, cx, cy)
# Iberia 118 GWs; CE total ~2.5 TWs; FCR 15 GW/Hz and load 3 GW/Hz shared by KE
C = []
for kw, kc, ke in ((500, 1600, 400), (700, 1400, 400), (400, 1500, 600), (300, 1700, 500)):
    for x1 in (10, 20, 40):
        for x2 in (60, 120, 200):
            C.append((kw, kc, ke, x1, x2))
print(f"{'W/C/E GWs':14s} {'X1/X2':8s} | modes f Hz (zeta %, Iberia share), > 0.1 Hz          | COI / West mHz @80 | rms COI vs Bassecourt")
rows = []
for kw, kc, ke, x1, x2 in C:
    KE = [118.0, kw, kc, ke]; tot = kw + kc + ke
    R = [0.0] + [15.0 * k / tot for k in (kw, kc, ke)]; DL = [0.0] + [3.0 * k / tot for k in (kw, kc, ke)]
    A, M, K = chain(KE, [36.0, x1, x2], R, DL); lam, vec = np.linalg.eig(A); md = []
    for l, v in zip(lam, vec.T):
        if l.imag > 0.1 * 2 * np.pi:
            e = np.abs(v[4:8]) ** 2 * M; md.append((l.imag / 2 / np.pi, -l.real / abs(l) * 100, e[0] / e.sum()))
    md.sort()
    A2 = A.copy(); k0 = K[0]; n = 4                              # import as a load on West (Iberia decoupled: CE's response only)
    A2[n + 1, 0] = 0; A2[n + 1, 1] += k0 / M[1]; x = np.zeros(A.shape[0]); fw, fc = [], []
    for j in range(len(t)):
        u = np.zeros(A.shape[0]); u[n + 1] = -imp[j] / M[1]
        if j: x = x + (t[j] - t[j - 1]) * (A2 @ x + u)
        fw.append(x[n + 1]); fc.append(sum(KE[i] * x[n + i] for i in (1, 2, 3)) / tot)
    fw, fc = np.array(fw), np.array(fc); k8 = np.searchsorted(t, 80.0); m = t >= 76.5
    rms = 1000 * np.sqrt(np.mean((fc[m] - bas[m]) ** 2))
    near = min(md, key=lambda z: abs(z[0] - 0.2)) if md else (np.nan, np.nan, np.nan)
    rows.append((abs(near[0] - 0.2) + (0 if near[2] > 0.15 else 1), kw, kc, ke, x1, x2, md, fc[k8], fw[k8], rms))
for sc, kw, kc, ke, x1, x2, md, c8, w8, rms in sorted(rows)[:12]:
    print(f"{kw:4d}/{kc:4d}/{ke:4d} {x1:3d}/{x2:3d}  | " + "  ".join(f"{f:.3f} ({z:.1f}, {s:.2f})" for f, z, s in md) + f" | {1000 * c8:+5.0f} / {1000 * w8:+5.0f} | {rms:5.1f}")
