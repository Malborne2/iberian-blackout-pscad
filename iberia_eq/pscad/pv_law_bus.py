r"""Fit of patch_pv2.py's law (v112) on the load bus voltages: linear band v0..v1 of the lowest of five samples over 1 s, latched (RUNLOG sec 199, claude-paper).
usage: pv_law_bus.py <lbv.npz> <weights json> <ramp MW> [abs|rel]   env HOLD=0: no 1 s hold (law of the present 200 MW band)   rel = kV above each bus's own highest held voltage before r 76"""
import sys, os, json, numpy as np
z = np.load(sys.argv[1]); w = json.load(open(sys.argv[2])); R = float(sys.argv[3]); g = z["g"]; B = [b for b in w]; W = np.array([w[b] for b in B]); W = W / W.sum(); V = np.array([z[b] for b in B]); n = 12
held = np.min([np.roll(V, k * n + k // 2, 1) for k in range(5 if os.environ.get("HOLD", "1") == "1" else 1)], axis=0); held[:, :52] = held[:, 52:53]; H = np.maximum.accumulate(held, 1); q = (g >= 72) & (g <= 80.9); i76 = np.searchsorted(g, 76.); base = H[:, i76:i76 + 1]; at = lambda x: np.searchsorted(g, x)
print("highest held before r 76 / 78 / 79.5:", {b: tuple(round(float(H[j, at(x)]), 1) for x in (76, 78, 79.5)) for j, b in enumerate(B)}); tgt = R * np.clip((g - 77.94) / 1.5, 0, 1)
for mode in sys.argv[4:] or ("abs", "rel"):
    X = H - base if mode == "rel" else H; o = []
    for v0 in (np.arange(0, 16, 1.) if mode == "rel" else np.arange(424, 452, 1.)):
        for wd in (6., 10., 15., 20., 30.):
            s = W @ np.clip((X - v0) / wd, 0, 1); e = s - s[at(76)]; k = min(4447., max(0., float((e[q] @ tgt[q]) / max(e[q] @ e[q], 1e-9)))); o.append((np.sqrt(np.mean((k * e - tgt)[q]**2)), v0, wd, k, k * s[at(76)], *[k * e[at(x)] for x in (77, 78, 78.5, 79, 79.5, 80.9)]))
    print(mode, "rms | v0 | width | total MW | lost by r 76 | added at r 77 78 78.5 79 79.5 80.9")
    for a in sorted(o)[:7]: print("  " + " ".join(f"{x:7.0f}" for x in a))
