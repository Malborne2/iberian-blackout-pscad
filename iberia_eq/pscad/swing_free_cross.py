"""Test of the dip estimate: predict the Carmona minimum of each PSCAD record from every other one (record + model difference). usage: swing_free_cross.py <dir with <run>_ref.npy> <run> <run> ..."""
import sys, numpy as np, swing_free_pred as p, swing_free as sf
d, R = sys.argv[1], sys.argv[2:]; i = sf.COL.index("WAN"); G = p.G; w = (G > 79.8) & (G < 81.2); M, Y = {}, {}
for k in R: a = np.load(f"{d}/{k}_ref.npy"); M[k] = np.interp(G, a[:, 0], a[:, i]); Y[k] = np.interp(G, *p.rec(k, "CAR"))
e = []
for a in R:
    q = {b: round(float((Y[b] + M[a] - M[b])[w].min()) - float(Y[a][w].min())) for b in R if b != a}; e += q.values(); print(f"{a:18s} actual {Y[a][w].min():.0f} kV | error of the estimate from", q, "| from the model alone", round(float(M[a][w].min() - 17 - Y[a][w].min())))
print(f"estimate from another record: mean {np.mean(e):+.0f}, rms {np.sqrt(np.mean(np.square(e))):.0f} kV")
