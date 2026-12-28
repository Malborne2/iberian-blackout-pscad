"""Voltage magnitude at low frequency: fixed 50 Hz phasor against measures that do not depend on the frequency (RUNLOG sec 96, agent claude-paper).
usage: pmu_check.py <run> [r ...]    A: 3-cycle correlation at 50 Hz; B: the same at the momentary frequency; C: rms of the three phases, 60 ms mean"""
import os, sys, numpy as np
from legacy_out import load
t, c = load(os.path.join(os.environ["PSCAD_RUNS"], sys.argv[1]), "v2"); r = np.asarray(t, float) - 12; v = np.array([np.asarray(c[f"V_CAR[{i}]"], float) for i in (1, 2, 3)]); a = np.exp(2j * np.pi / 3)
s = (v[0] + a * v[1] + a * a * v[2]) / 3; s2 = (v[0] + a * a * v[1] + a * v[2]) / 3
W = np.array([np.asarray(c[k], float) for k in c if k.startswith("SyncUnit(") and k.endswith(":Wspd")]); W = W * (50 if np.median(W) < 2 else 50 / (100 * np.pi) if np.median(W) > 200 else 1); f = np.median(W, 0)
print("sample step [ms]", round(1e3 * np.median(np.diff(t)), 3), "phase voltages oscillate:", bool(np.std(v[0][r < r[0] + .5]) > 50))
for x in map(float, sys.argv[2:] or (79, 81, 82, 83, 83.3, 83.5, 83.7, 83.9, 84.2)):
    w = abs(r - x) <= .03; tt = t[w]; fx = f[w].mean(); g = lambda q: max(abs(np.mean(s[w] * np.exp(-2j * np.pi * q * tt))), abs(np.mean(s[w] * np.exp(2j * np.pi * q * tt)))) * 2 / np.sqrt(2) * np.sqrt(3) * (.5 if False else 1)
    rms = np.sqrt((v[:, w] ** 2).sum(0).mean()); print(f"r {x:5.1f}  f {fx:5.2f} Hz   A {g(50):6.1f}   B {g(fx):6.1f}   C {rms:6.1f}   A/B {g(50) / g(fx):.3f}")
