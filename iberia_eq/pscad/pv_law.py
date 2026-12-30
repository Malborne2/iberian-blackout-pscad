r"""Can voltage-driven trips of small PV replace the timed ramp? (RUNLOG sec 196, claude-paper)
usage: pv_law.py <out.png> <G record>=<build> <C record>=<build> <ramp MW> [smallest sigma, kV]
Law: a plant's small PV trips and stays off, share = normal distribution (mu, sigma) of the highest voltage held for T s. Voltage = VDF of each large plant, weight = its Sbase.
Self-consistent: the record contains the ramp, so its voltages are right if the law gives the same loss at the same time. Total small PV 4,447 MW (SOURCES sec 33)."""
import sys, re, numpy as np; from scipy.stats import norm; from scipy.ndimage import minimum_filter1d; from scipy.optimize import least_squares; from legacy_out import load
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
SM = float(sys.argv[5]) / 400 if len(sys.argv) > 5 else 0.
W = "C:/PSCAD_work/claude-main"; R = float(sys.argv[4]); TOT = 4447.; dt = .02
def get(s):
    rec, b = s.split("="); bf = f"{W}/{b}/v2.gf81_x86"; fs = re.sub(r"&\s*\n\s*&", "", open(bf + "/Main.f", encoding="latin-1").read())
    cl = [[q.strip() for q in a.split(",")] for a in re.findall(r"CALL RES_PlantDyn\((.*?)\)\s*\n", fs, flags=re.S)]; o = list(dict.fromkeys(re.findall(r'Path="Main.0..(RES_Plant.\d+.):', open(bf + "/v2.map", encoding="latin-1").read())))
    t, c = load(f"{W}/v2_runs/{rec}", "v2"); r = np.asarray(t) - 12; g = np.arange(np.ceil(r[0] / dt) * dt, r[-1], dt)
    return g, {a[2]: (np.interp(g, r, np.asarray(c[n + ":VDF"], float)[:len(r)]), a[3]) for n, a in zip(o, cl)}
ga, A = get(sys.argv[2]); gc, C = get(sys.argv[3]); k = [n for n in A if n in C]; m = ga < gc[0]; r = np.r_[ga[m], gc]; V = np.array([np.r_[A[n][0][m], C[n][0]] for n in k])
def num(x):
    try: return float(x.replace("_", "").rstrip("dD"))
    except ValueError: return np.nan
w = np.array([num(A[n][1]) for n in k]); print(f"{len(k)} plants, r {r[0]:.1f}-{r[-1]:.1f}; Sbase read for {np.isfinite(w).sum()}"); w = np.where(np.isfinite(w), w, np.nanmean(w) if np.isfinite(w).any() else 1.); w /= w.sum()
def held(T): n = max(1, int(T / dt)); return np.maximum.accumulate(minimum_filter1d(V, n, axis=1, origin=(n - 1) // 2), axis=1)
q = (r >= 72) & (r <= 81); tgt = R * np.clip((r - 77.94) / 1.5, 0, 1); fig, ax = plt.subplots(2, 1, figsize=(9, 7), sharex=True); ax[0].plot(r[q], (w @ V)[q] * 400, "k"); ax[0].set_ylabel("Mean plant voltage [kV]")
ax[1].plot(r[q], tgt[q], "k--", label=f"timed ramp {R:g} MW")
for T in (.2, .5, 1., 1.5):
    H = held(T); f = lambda p: TOT * (w @ norm.cdf((H - p[0]) / (SM + abs(p[1])))); best = min((least_squares(lambda p: ((f(p) - f(p)[r >= 72][0]) - tgt)[q][::5] / 1000, [mu, s], x_scale=[.02, .01]) for mu in (1.08, 1.12, 1.16) for s in (.01, .03)), key=lambda z: z.cost)
    y = f(best.x); d = y - y[r >= 72][0]; at = lambda x: d[np.searchsorted(r, x)]
    print(f"T {T:.1f} s: mu {best.x[0]*400:.0f} kV, sigma {(SM + abs(best.x[1]))*400:.1f} kV | lost before r 72 {y[r >= 72][0]:.0f} MW | added r 76.4 {at(76.4):.0f}, 78 {at(78):.0f}, 78.5 {at(78.5):.0f}, 79 {at(79):.0f}, 79.5 {at(79.5):.0f}, 81 {at(80.98):.0f} | rms {np.sqrt(np.mean((d - tgt)[q]**2)):.0f} MW"); ax[1].plot(r[q], d[q], label=f"voltage law, held {T:g} s")
ax[1].set_ylabel("Extra loss [MW]"); ax[1].set_xlabel("Seconds after 12:32:00"); ax[1].legend(); [a.grid(alpha=.3) for a in ax]; fig.tight_layout(); fig.savefig(sys.argv[1], dpi=110)
