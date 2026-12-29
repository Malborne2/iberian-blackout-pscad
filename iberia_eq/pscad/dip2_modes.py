r"""Carmona after the Granada trip split into damped swings, and which machine moves in each (RUNLOG sec 152, agent claude-paper).
usage: python dip2_modes.py <stage B2 run>
One set of damped cosines (common poles, matrix pencil on Carmona, PFR and the machine speeds together, r 57.8-70) plus constant and slope; the table gives each swing's part of Carmona in kV and its speed amplitude / phase per machine."""
import os, sys, numpy as np
from legacy_out import load
t, c = load(os.path.join(os.environ["PSCAD_RUNS"], sys.argv[1]), "v2"); r = np.asarray(t) - 12; dt = .05; g = np.arange(57.8, 70, dt); n = max(1, int(.1 / np.median(np.diff(r))))
S = lambda x: np.interp(g, r, np.convolve(np.asarray(x)[:len(r)], np.ones(n) / n, "same"))
sig = {"Carmona": S(np.sqrt(sum(np.asarray(c[f"V_CAR[{j}]"]) ** 2 for j in (1, 2, 3)))), "PFR": S(c["PFR"])}
for k in sorted(k for k in c if k.startswith("SyncUnit(") and k.endswith(":Wspd")): sig[k[8:-5]] = S(c[k]) / 2 / np.pi * 1000
N = len(g); L = N // 3; lin = np.column_stack([np.ones(N), g - g.mean()]); rows = []
for y in sig.values(): z = y - lin @ np.linalg.lstsq(lin, y, rcond=None)[0]; z = z / (z.std() + 1e-9); rows.append(np.array([z[i:i + L + 1] for i in range(N - L)]))
V = np.linalg.svd(np.vstack(rows), full_matrices=False)[2][:10].T; z = np.linalg.eigvals(np.linalg.pinv(V[:-1]) @ V[1:]); s = np.log(z) / dt; s = np.array(sorted((q for q in s if .08 < q.imag / 2 / np.pi < 1.2 and -q.real / abs(q) < .5), key=lambda q: q.imag))
tt = g - g[0]; B = np.column_stack([lin] + [f(q.imag * tt) * np.exp(q.real * tt) for q in s for f in (np.cos, np.sin)]); T = [58.3, 59, 60, 61.1, 61.6, 62.5, 63.5, 64.5]
co = {k: np.linalg.lstsq(B, y, rcond=None)[0] for k, y in sig.items()}; y = sig["Carmona"]; print("fit error Carmona %.2f kV" % np.std(y - B @ co["Carmona"])); print("Carmona part [kV] at r   " + " ".join(f"{x:5.1f}" for x in T))
for i, q in enumerate(s): p = B[:, 2 + 2 * i:4 + 2 * i] @ co["Carmona"][2 + 2 * i:4 + 2 * i]; print(f"{q.imag / 2 / np.pi:.2f} Hz, damping {100 * -q.real / abs(q):3.0f} %    " + " ".join(f"{np.interp(x, g, p):+5.1f}" for x in T))
for i, q in enumerate(s):
    a = {k: complex(v[2 + 2 * i], -v[3 + 2 * i]) for k, v in co.items() if k not in ("Carmona", "PFR")}; md = np.median([v.real for v in a.values()]) + 1j * np.median([v.imag for v in a.values()]); big = sorted(a, key=lambda k: -abs(a[k] - md))[:4]
    print(f"{q.imag / 2 / np.pi:.2f} Hz: most units {abs(md):.1f} mHz; " + "; ".join(f"unit {k} P {np.mean(c['SyncUnit' + k + ':POUT']):+.2f}: {abs(a[k]):.1f} mHz, {np.degrees(np.angle(a[k] / md)):+.0f} deg" for k in big))
