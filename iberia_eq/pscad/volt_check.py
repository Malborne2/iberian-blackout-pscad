r"""Independent check of the plotted 400 kV voltage (RUNLOG sec 127, agent claude-paper).
usage: volt_check.py <run> [bus]   Raw phase waveforms -> line-line rms by methods that share no code with report_overlay.py / pmu.py:
  rms   rms of the three phases to ground, 60 ms centred          ll   rms of the three line-line voltages (no zero sequence), 60 ms centred
  pos   positive-sequence magnitude at the momentary frequency    pk   median of the instantaneous space-vector length, 20 ms (no window tied to 50 Hz)
  neg / zero / harm  = negative sequence, zero sequence, rest, in % of pos.   A synthetic sweep with a known answer runs first."""
import os, sys, numpy as np
from legacy_out import load
a = np.exp(2j * np.pi / 3); K = np.sqrt(1.5)
def box(x, n): 
    c = np.cumsum(np.insert(x, 0, 0 * x[:1])); i = np.arange(len(x)); l = np.maximum(i - n // 2, 0); h = np.minimum(i + n // 2 + 1, len(x)); return (c[h] - c[l]) / (h - l)
def methods(t, v):
    dt = t[1] - t[0]; n = int(round(.06 / dt)); va, vb, vc = v; p = 2 / 3 * (va + a * vb + a * a * vc)      # p = Vp e^{jwt}
    rms = np.sqrt(box(va**2 + vb**2 + vc**2, n)); ll = np.sqrt(box((va - vb)**2 + (vb - vc)**2 + (vc - va)**2, n) / 3)
    w = np.angle(box(p[1:] * np.conj(p[:-1]), n)); w = np.append(w, w[-1]); th = np.cumsum(w) - w[0]
    pos = np.abs(box(p * np.exp(-1j * th), n)) * K; neg = np.abs(box((p - box(p * np.exp(-1j * th), n) * np.exp(1j * th)) * np.exp(1j * th), n)) * K   # positive sequence removed first: it leaks into this window off 50 Hz
    m = np.abs(p) * K; k = int(round(.02 / dt)); pk = np.array([np.median(m[max(0, i - k // 2):i + k // 2 + 1]) for i in range(len(m))])
    z = np.sqrt(box(((va + vb + vc) / 3)**2, n) * 3); h = np.sqrt(np.maximum(rms**2 - pos**2 - neg**2 - z**2, 0))
    return dict(rms=rms, ll=ll, pos=pos, pk=pk, neg=neg, zero=z, harm=h, f=w / dt / 2 / np.pi)
if __name__ == "__main__":
    t = np.arange(0, 4, .001); f = 50 - 1.5 * t; V = 450 - 20 * t; th = 2 * np.pi * np.cumsum(f) * .001; q = methods(t, [V / K * np.cos(th + x) for x in (0, -2 * np.pi / 3, 2 * np.pi / 3)])
    i = np.abs(t - 3).argmin(); print("synthetic 45.5 Hz, true 390.0 kV:", {k: round(float(q[k][i]), 1) for k in ("rms", "ll", "pos", "pk")})
    for run in sys.argv[1].split(","):
        b = sys.argv[2] if len(sys.argv) > 2 else "CAR"; T, c = load(os.path.join(os.environ["PSCAD_RUNS"], run), "v2"); T = np.asarray(T); r = T - 12
        v = [np.asarray(c[f"V_{b}[{i}]"]) for i in (1, 2, 3)]; s = 400 if np.abs(v[0]).max() < 5 else 1; amp = np.sqrt(np.mean(v[0][:400]**2 + v[1][:400]**2 + v[2][:400]**2)) * s
        q = methods(T, [x * s for x in v]); g = [77, 79, 80.42, 81, 81.32, 82, 82.5, 83, 83.5, 83.7, 84.2]
        print(run, b, "dt", round(T[1] - T[0], 5), "raw peak", round(float(np.abs(v[0][:100]).max()), 4), "start", round(float(amp), 1)); print("  r    ", *[f"{x:7.2f}" for x in g])
        for k in ("rms", "ll", "pos", "pk", "f"): print(f"  {k:5s}", *[f"{np.interp(x, r, q[k]):7.1f}" for x in g])
        for k in ("neg", "zero", "harm"): print(f"  {k:4s}%", *[f"{100 * np.interp(x, r, q[k]) / np.interp(x, r, q['pos']):7.1f}" for x in g])
