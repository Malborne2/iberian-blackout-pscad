"""Whole-curve error against the measurement (owner 2026-12-28: judge the full swing curve, not single times; RUNLOG sec 68, agent claude-paper).
exchange [MW]: Final Report Fig 4-91 (PMU, less 1,000 MW HVDC); Carmona [kV]: Fig 3-7b. RMS over r 76.5-82.0 (all) and 79.5-82.0 (swing), 10 ms grid; pct = RMS / RMS of the measured curve about its mean in that window (100 % = no better than a constant).
usage: curve_err.py <run> ...      as a module: err(r, flow, r2, kv) -> dict"""
import sys, numpy as np; import swing_free_pred as p; from concurrent.futures import ProcessPoolExecutor
F1, F7 = p.rd("targets_fig4-91.csv"), p.rd("targets_fig3-7b.csv"); ok = np.isfinite(F1["P_pmu_MW"]); ov = np.isfinite(F7["Vmax_400kV"]); W = {"all": (76.5, 82.0), "swing": (79.5, 82.0)}
def err(r, y, rv=None, v=None):
    o = {}
    for k, (a, b) in W.items():
        g = np.arange(a, min(b, r[-1]), .01); m = np.interp(g, F1["t_sim_s"][ok], F1["P_pmu_MW"][ok]) - 1000; o[k] = float(np.sqrt(np.mean((np.interp(g, r, y) - m) ** 2))); o[k + "_pct"] = 100 * o[k] / float(m.std())
        if v is not None: o["V_" + k] = float(np.sqrt(np.mean((np.interp(g, rv, v) - np.interp(g, F7["t_sim_s"][ov], F7["Vmax_400kV"][ov])) ** 2)))
    return o
def one(run): return run, err(*p.rec(run, "PFR"), *p.rec(run, "CAR"))
if __name__ == "__main__":
    print(f"{'run':18s} exchange all / swing [MW] (pct)        Carmona all / swing [kV]")
    with ProcessPoolExecutor(4) as ex: [print(f"{n:18s} {e['all']:5.0f} ({e['all_pct']:3.0f} %) / {e['swing']:5.0f} ({e['swing_pct']:3.0f} %)      {e['V_all']:5.1f} / {e['V_swing']:5.1f}", flush=True) for n, e in ex.map(one, sys.argv[1:])]
