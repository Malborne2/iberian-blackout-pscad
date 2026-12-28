"""Carmona dip over the WHOLE swing, r 79.0-81.2 (RUNLOG sec 80, agent claude-paper; the owner saw that the earlier window from r 79.8 missed the first dip).
Per run: every separate dip (local minimum of the 100 ms mean at least 4 kV below the voltage on both sides), the lowest value, and the mean shortfall below the measured curve (Fig 3-7b).
usage: dip_measure.py <run> ... [--fig out.png]"""
import sys, numpy as np, curve_err as ce, swing_free_pred as p; from concurrent.futures import ProcessPoolExecutor
A, B = 79.0, 81.2; g = np.arange(A, B, .01); V = ce.F7; M = np.interp(g, V["t_sim_s"][ce.ov], V["Vmax_400kV"][ce.ov])
def one(run):
    r, v = p.rec(run, "CAR"); n = max(1, int(.1 / (r[1] - r[0]))); y = np.interp(g, r, np.convolve(v, np.ones(n) / n, "same")); D = []
    for i in range(1, len(y) - 1):
        if y[i] <= y[i - 1] and y[i] < y[i + 1]:
            l = i - 1                                            # rise on each side before the curve goes lower than this minimum
            while l > 0 and y[l] >= y[i]: l -= 1
            h = i + 1
            while h < len(y) - 1 and y[h] >= y[i]: h += 1
            if min(y[l:i].max() if i > l else 0, y[i:h + 1].max()) - y[i] >= 4: D.append((round(float(g[i]), 2), round(float(y[i]), 1)))
    return run, D, float(y.min()), float(g[y.argmin()]), float(np.maximum(M - y, 0).mean()), r, np.convolve(v, np.ones(max(1, n // 5)) / max(1, n // 5), "same")
if __name__ == "__main__":
    a = sys.argv[1:]; fig = a.pop(a.index("--fig") + 1) if "--fig" in a else None; a = [x for x in a if x != "--fig"]
    with ProcessPoolExecutor(4) as ex: Q = list(ex.map(one, a))
    print(f"measured lowest {M.min():.1f} kV @{g[M.argmin()]:.2f}")
    for q in Q: print(f"{q[0]:18s} lowest {q[2]:.1f} @{q[3]:.2f} | mean shortfall {q[4]:4.1f} kV | dips {q[1]}")
    if fig:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        f, ax = plt.subplots(figsize=(9, 5)); ax.plot(V["t_sim_s"][ce.ov], V["Vmax_400kV"][ce.ov], "k", lw=2.8, label="Measured (Final Report Fig 3-7b)")
        for c, q in zip(["#0072B2", "#E69F00", "#009E73", "#CC79A7"], Q): ax.plot(q[5], q[6], color=c, lw=1.6, label=f"{q[0]}: lowest {q[2]:.0f} kV at {q[3]:.2f} s")
        ax.set_xlim(78.8, 81.6); ax.set_ylim(405, 470); ax.grid(alpha=.25); ax.legend(frameon=False, fontsize=9, loc="lower right"); ax.set_xlabel("Time after 12:32:00 [s]"); ax.set_ylabel("Carmona 400 kV bus [kV]"); f.tight_layout(); f.savefig(fig, dpi=130)
