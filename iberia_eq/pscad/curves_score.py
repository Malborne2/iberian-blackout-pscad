r"""One table for all saved main curves (main_curves.py): start-up, K, G and C stages against the report (RUNLOG sec 211, claude-paper). usage: curves_score.py <folder> [name part ...]"""
import sys, os, glob, csv, numpy as np, swing_free_pred as p
B = np.array(sorted((float(x["t_sim_s"]), float(x["V_carmona_kV"])) for x in csv.DictReader(open("../../data/targets_fig1-8.csv", encoding="utf-8")) if x["V_carmona_kV"])).T
F, V = p.rd("targets_fig4-91.csv"), p.rd("targets_fig3-7b.csv"); o, q = np.isfinite(F["P_pmu_MW"]), np.isfinite(V["Vmax_400kV"]); FX, FY = F["t_sim_s"][o], F["P_pmu_MW"][o] - 1000; VX, VY = V["t_sim_s"][q], V["Vmax_400kV"][q]
for f in sorted(glob.glob(sys.argv[1] + "/*.npz")):
    n = os.path.basename(f)[:-4]
    if len(sys.argv) > 2 and not any(s in n for s in sys.argv[2:]): continue
    z = np.load(f); r = z["t"] - 12; y = z["PFR"]; v = np.convolve(z["V_CAR"], np.ones(8) / 8, "same"); v = v if np.median(v) > 300 else v * 1000; m = lambda s, a, b: float(s[(r >= a) & (r < b)].mean())
    if r[-1] < 2: print(f"{n:10s} A/B, end t {r[-1]+12:.1f}"); continue
    if r[0] < 5: e = v - np.interp(r, *B); print(f"{n:10s} K | Carmona - report r 10-20 {m(e,10,20):+.1f}, 30-40 {m(e,30,40):+.1f}, 45-54.5 {m(e,45,54.5):+.1f} | AC exchange r 20 {m(y,19,21):.0f}, 35 {m(y,34,36):.0f}, 53 {m(y,52,54):.0f} MW"); continue
    if r[0] < 60: e = v - np.interp(r, *B); w = (r > 57.3) & (r < 75.8); print(f"{n:10s} G | Carmona - report r 59.5-66 {m(e,59.5,66):+.1f}, 67-75.8 {m(e,67,75.8):+.1f}, rms {np.sqrt((e[w]**2).mean()):.2f} | exchange r 75.5 {m(y,75.2,75.8):.0f} | trips", {str(a)[2:]: round(float(b) - 12, 2) for a, b in zip(z["trips"], z["trip_t"]) if np.isfinite(b)}); continue
    w = (FX > 76.5) & (FX < 82); a = np.arange(76.5, 82, .01); rms = np.sqrt(np.mean((np.interp(a, r, y) - np.interp(a, FX, FY)) ** 2)); s = np.convolve(y, np.ones(4) / 4, "same"); c = [round(float(r[i]), 2) for i in np.flatnonzero(np.diff(np.sign(s))) if 79.8 < r[i] < 81.45][:3]
    g = lambda x0, x1: (lambda h: np.sqrt(np.mean((np.interp(h, r, v) - np.interp(h, VX, VY)) ** 2)))(np.arange(x0, x1, .01)); T = {str(a)[2:]: float(b) - 12 for a, b in zip(z["trips"], z["trip_t"]) if np.isfinite(b)}
    print(f"{n:10s} C | exchange rms {rms:.0f} MW, crossings {c} | Carmona rms r 76.5-80 {g(76.5,80):.1f}, 80-83 {g(80,83):.1f}, 83-83.7 {g(83,83.7):.1f} kV | Cuenca {T.get('R11_Cuenca', float('nan')):.2f}, first {min(T, key=T.get) if T else '-'}")
