r"""Loss of the v112 small-PV law as 16 equal steps for the existing UN0-UN15, to test it from a v102 snapshot (RUNLOG sec 204, claude-paper).
usage: pv_law_steps.py <lbv.npz> <weights json> <offset kV> <width kV>   lbv = load bus voltages of a run; also the check of the run made with these steps: same call on its own voltages"""
import sys, json, numpy as np
z = np.load(sys.argv[1]); w = json.load(open(sys.argv[2])); d, wd = float(sys.argv[3]), float(sys.argv[4]); g = z["g"]; B = list(w); W = np.array([w[b] for b in B]); W /= W.sum(); V = np.array([z[b] for b in B])
h = np.min([np.roll(V, k * 12 + k // 2, 1) for k in range(5)], axis=0); h[:, :52] = h[:, 52:53]; H = np.maximum.accumulate(h, 1); i = np.searchsorted(g, 76.); s = 4447 * (W @ np.clip((H - H[:, i:i + 1] - d) / wd, 0, 1)); j = np.searchsorted(g, 80.0); M = s[j]
t = [round(float(g[np.argmax(s >= M * (k + .5) / 16)]), 3) for k in range(16)]; print(f"loss by r 80.0: {M:.0f} MW, by r 80.9: {s[np.searchsorted(g, 80.9)]:.0f}; step times r:", t)
print("per bus at r 80 [MW]:", {b: round(float(4447 * W[n] * np.clip((H[n, j] - H[n, i] - d) / wd, 0, 1))) for n, b in enumerate(B)}); print("v0 [kV]:", {b: round(float(H[n, i] + d), 1) for n, b in enumerate(B)})
