"""Predicted PSCAD curves for swing_free.py variants: PSCAD record of the base case + (variant - "ref" = run with marec=1) of the model, against the report.
usage: swing_free_pred.py <base run> <dir with .npy from swing_free.py --out> <variant names ...> [--check <other PSCAD run>]"""
import csv, os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from legacy_out import load; import swing_free as sf
DAT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data")
def rd(n):
    R = list(csv.DictReader(open(os.path.join(DAT, n), encoding="utf-8"))); return {k: np.array([float(r[k]) if r[k] else np.nan for r in R]) for k in R[0] if k != "source"}
def rec(run, bus):
    t, c = load(os.path.join(os.environ["PSCAD_RUNS"], run), "v2"); q = np.ones(20) / 20
    v = c["PFR"] if bus == "PFR" else np.sqrt(sum(np.asarray(c[f"V_{bus}[{i}]"], float) ** 2 for i in (1, 2, 3))); return t - 12, np.convolve(v, q, "same")
G = np.arange(76.4, 81.3, .01)
def pred(base, d, name, bus="CAR"):
    i = sf.COL.index("PFR" if bus == "PFR" else {"CAR": "WAN"}.get(bus, bus)); b, v = (np.load(os.path.join(d, f"{base}_{n}.npy")) for n in ("ref", name)); r, y = rec(base, bus)
    return np.interp(G, r, y) + np.interp(G, v[:, 0], v[:, i]) - np.interp(G, b[:, 0], b[:, i])
if __name__ == "__main__":
    base, d, names = sys.argv[1], sys.argv[2], sys.argv[3:]; F = rd("targets_fig3-7b.csv"); at = [77, 78, 78.6, 79, 79.3, 79.6, 79.8, 80, 80.2, 80.4, 80.6, 80.8, 81, 81.2]
    print("Carmona   " + " ".join(f"{x:5.1f}" for x in at)); print("measured  " + " ".join(f"{np.interp(x, F['t_sim_s'], F['Vmax_400kV']):5.0f}" for x in at)); r, y = rec(base, "CAR"); print(f"{base[:9]:9s} " + " ".join(f"{np.interp(x, r, y):5.0f}" for x in at))
    for n in names:
        p = pred(base, d, n); w = (G > 79.8) & (G < 81.25); print(f"{n[:9]:9s} " + " ".join(f"{np.interp(x, G, p):5.0f}" for x in at) + f"  min {p[w].min():.0f}")
