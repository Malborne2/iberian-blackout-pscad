"""Dip at Carmona during the second swing with France, r 80.95-81.7 (RUNLOG sec 94, agent claude-paper). dip_measure.py ended at r 81.2 and did not show it.
usage: third_dip.py <run> ...     100 ms mean; measured = Fig 3-7b; also V at FR / CAT / MAD and the France flow at the dip, tie opening, trips after r 80.9"""
import os, sys, numpy as np, curve_err as ce
from concurrent.futures import ProcessPoolExecutor
from legacy_out import load
G = np.arange(80.95, 81.7, .01); MV = np.interp(G, ce.F7["t_sim_s"][ce.ov], ce.F7["Vmax_400kV"][ce.ov])
def one(run):
    t, c = load(os.path.join(os.environ["PSCAD_RUNS"], run), "v2"); r = np.asarray(t, float) - 12; n = max(1, int(round(.1 / np.median(np.diff(r)))))
    s = lambda v: np.interp(G, r, np.convolve(v, np.ones(n) / n, "same")); V = lambda b: s(np.sqrt(sum(np.asarray(c[f"V_{b}[{i}]"], float) ** 2 for i in (1, 2, 3))))
    v = V("CAR"); i = v.argmin(); op = np.flatnonzero(np.asarray(c["BRKFR"]) > .5); p = s(np.asarray(c["PFR"], float))
    return f"{run:16s} lowest {v[i]:.1f} @{G[i]:.2f} (measured there {MV[i]:.1f}, short {MV[i] - v[i]:.1f}) | mean shortfall to 81.4 {np.maximum(MV - v, 0)[G < 81.4].mean():.1f} kV | FR {V('FR')[i]:.0f} CAT {V('CAT')[i]:.0f} MAD {V('MAD')[i]:.0f} | flow {p[i]:.0f} MW | tie opens {r[op[0]]:.2f}"
if __name__ == "__main__":
    print(f"measured lowest {MV.min():.1f} @{G[MV.argmin()]:.2f}")
    with ProcessPoolExecutor(4) as ex: [print(q, flush=True) for q in ex.map(one, sys.argv[1:])]
