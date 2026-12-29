r"""Frequency and damping of the Morocco-Iberia swing mode, linearised from the phasor model at the start state (RUNLOG sec 152, agent claude-paper).
[FR] text at Fig 4-30: inter-area mode Morocco - Iberia about 0.5 Hz; East-Centre-West about 0.2 Hz.
usage: python ma_mode.py <run>    fits damped cosines (matrix pencil) to Moroccan minus Iberian machine speed after the Granada trip in the PSCAD record"""
import os, sys, numpy as np
from legacy_out import load
def pencil(y, dt, order=8):
    y = np.asarray(y) - np.mean(y); N = len(y); L = N // 3; Y = np.array([y[i:i + L + 1] for i in range(N - L)]); U, s, V = np.linalg.svd(Y, full_matrices=False); V = V[:order].T
    z = np.linalg.eigvals(np.linalg.pinv(V[:-1]) @ V[1:]); Z = np.vander(z, N, increasing=True).T; a = np.linalg.lstsq(Z, y.astype(complex), rcond=None)[0]; s = np.log(z) / dt
    return sorted(((abs(x), q.imag / 2 / np.pi, -q.real / abs(q)) for x, q in zip(a, s) if .05 < q.imag / 2 / np.pi < 1.5), reverse=True)[:4]
if __name__ == "__main__":
    t, c = load(os.path.join(os.environ["PSCAD_RUNS"], sys.argv[1]), "v2"); r = np.asarray(t) - 12; ws = [k for k in c if k.startswith("SyncUnit(") and k.endswith(":Wspd")]; dt = .05; g = np.arange(57.6, 70, dt); n = max(1, int(.1 / np.median(np.diff(r))))
    F = {k: np.interp(g, r, np.convolve(np.asarray(c[k])[:len(r)], np.ones(n) / n, "same")) / 2 / np.pi * 1000 for k in ws}; md = np.median(list(F.values()), 0)
    dev = {k: float(np.std(v - md)) for k, v in F.items()}
    for k in sorted(dev, key=dev.get)[-3:]: print(k, f"std {dev[k]:.1f} mHz, mean P {np.mean(c[k.replace('Wspd', 'POUT')]):+.3f} pu;", " ".join(f"{q:.3f} Hz (damping {100 * z:.0f} %, {a:.0f} mHz)" for a, q, z in pencil(F[k] - md, dt)))
    print("PFR:", " ".join(f"{q:.3f} Hz ({100 * z:.0f} %, {a:.0f} MW)" for a, q, z in pencil(np.interp(g, r, np.convolve(np.asarray(c["PFR"])[:len(r)], np.ones(n) / n, "same")), dt)))
