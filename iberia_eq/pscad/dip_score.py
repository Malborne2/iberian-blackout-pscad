"""Offline swing_free outputs against the Final Report: Carmona (Fig 3-7b) and the France flow (Fig 4-91).
usage: python dip_score.py <dir with .npy from swing_free --out> [--fig out.png --show name,name,...]
Carmona error: rms of the model WAN bus (nearest to Carmona, shifted to the report at r 76.4) minus the report trace, r 76.5-82. France error: rms of the AC tie flow minus the report
flow, r 76.5-81.4, after removing the offset at r 76.4 (the report curve includes HVDC)."""
import argparse, csv, glob, os
import numpy as np
from swing_free import COL
H = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(H, "..", "..", "data")
def rd(n, col):
    w = [q for q in csv.DictReader(open(os.path.join(DATA, n), encoding="utf-8")) if q.get(col)]
    t = np.array([float(q["t_sim_s"]) for q in w]); y = np.array([float(q[col]) for q in w]); i = np.argsort(t); return t[i], y[i]
V = rd("targets_fig3-7b.csv", "Vmax_400kV"); F = rd("targets_fig4-91.csv", "P_pmu_MW")
def curves(o):
    r = o[:, 0]; car = o[:, COL.index("WAN")]; p = o[:, 1]; car = car - np.interp(76.4, r, car) + np.interp(76.4, *V); return r, car, p - np.interp(76.4, r, p) + np.interp(76.4, *F)
def score(o):
    r, car, p = curves(o); g = np.arange(76.5, 82.0, 0.05); g2 = np.arange(76.5, 81.4, 0.02)
    ev = np.sqrt(np.mean((np.interp(g, r, car) - np.interp(g, *V)) ** 2)); ep = np.sqrt(np.mean((np.interp(g2, r, p) - np.interp(g2, *F)) ** 2))
    z = np.flatnonzero((r[1:] > 78.3) & (o[:-1, 1] < 0) & (o[1:, 1] >= 0)); zc = r[z[0] + 1] if len(z) else np.nan
    w = (r > 78) & (r < (zc if zc == zc else 82)); s = (r > 78) & (r < 82)
    return dict(ev=ev, ep=ep, peak=r[w][np.argmin(o[w, 1])], zero=zc, vmin=car[s].min(), v79=np.interp(79.0, r, car))
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("dir"); ap.add_argument("--fig"); ap.add_argument("--show"); a = ap.parse_args()
    O = {os.path.basename(f)[:-4].split("_", 1)[1]: np.load(f) for f in glob.glob(os.path.join(a.dir, "*.npy"))}
    S = {n: score(o) for n, o in O.items() if o.shape[1] == len(COL)}
    print(f"{'variant':22s} {'Carmona rms kV':>14s} {'France rms MW':>13s} {'peak r':>7s} {'zero r':>7s} {'CAR min 78-82':>13s} {'CAR r79':>8s}")
    for n, s in sorted(S.items(), key=lambda q: q[1]["ep"]):
        print(f"{n:22s} {s['ev']:14.1f} {s['ep']:13.0f} {s['peak']:7.2f} {s['zero']:7.2f} {s['vmin']:13.0f} {s['v79']:8.0f}")
    print(f"{'report':22s} {'':14s} {'':13s} {79.60:7.2f} {80.30:7.2f} {'':13s} {np.interp(79.0, *V):8.0f}")
    if a.fig:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        fig, ax = plt.subplots(2, 1, figsize=(11, 8), sharex=True)
        ax[0].plot(*V, "r", lw=2.4, label="Report"); ax[1].plot(*F, "r", lw=2.4, label="Report")
        for q in a.show.split(","):
            n, _, lab = q.partition("="); r, car, p = curves(O[n]); ax[0].plot(r, car, lw=1.3, label=lab or n); ax[1].plot(r, p, lw=1.3, label=lab or n)
        ax[0].set_ylabel("Carmona 400 kV [kV]"); ax[1].set_ylabel("Spain-France flow [MW]"); ax[1].set_xlabel("report time [s after 12:32:00]")
        ax[0].set_ylim(380, 480); ax[0].set_xlim(76, 83); ax[0].legend(fontsize=8); ax[0].set_title("Offline model on the v112 record: losses by clock or by relay")
        for x in ax: x.grid(alpha=.3)
        fig.tight_layout(); fig.savefig(a.fig, dpi=110)
