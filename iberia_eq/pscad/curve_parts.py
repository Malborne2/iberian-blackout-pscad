"""Where the France exchange error sits: RMS per part of the swing, and the error left after the best time shift (RUNLOG sec 79, agent claude-paper).  usage: curve_parts.py <run> ..."""
import sys, numpy as np, curve_err as ce, swing_free_pred as p
F = ce.F1; g = np.arange(76.5, 82.0, .01); M = np.interp(g, F["t_sim_s"][ce.ok], F["P_pmu_MW"][ce.ok]) - 1000; P = [(76.5, 79.5), (79.5, 80), (80, 80.5), (80.5, 81), (81, 81.3), (81.3, 82)]
def line(n, r, y):
    e = np.interp(g, r, y) - M; b = min((float(np.sqrt(np.mean((np.interp(g + d, r, y) - M) ** 2))), d) for d in np.arange(-.2, .21, .01))
    print(f"{n:18s} {np.sqrt(np.mean(e ** 2)):5.0f} | " + " ".join(f"{np.sqrt(np.mean(e[(g >= a) & (g < c)] ** 2)):6.0f}" for a, c in P) + f" | {b[1]:+.2f} s -> {b[0]:.0f}")
if __name__ == "__main__":
    print("run                  all | " + " ".join(f"{a:g}-{c:g}"[-11:].rjust(6) for a, c in P) + " | best shift (+ = run is late)"); a = np.isfinite(F["P_sim_MW"]); line("report simulation", F["t_sim_s"][a], F["P_sim_MW"][a] - 1000); [line(n, *p.rec(n, "PFR")) for n in sys.argv[1:]]
