"""Dip screen on the v93 settings (trips given, swing_free_steps.py): prints the whole time course of the swing against the measurement, not only the minimum (RUNLOG sec 56, agent claude-paper).
usage: dip_screen.py <record> "name:key=val,.." ...   keys of swing_free.py plus pf=Hz (threshold of the two Spanish pumped-storage groups, 49.5 as built), lf=Hz (added to all load-shedding thresholds)"""
import sys, numpy as np, swing_free as sf, swing_free_steps as ss, swing_free_pred as p
from concurrent.futures import ProcessPoolExecutor
BASE = {"ff": 0, "ma": 49.6, "nl": 2300, "ap": 1.2, "res": 1.0385, "p.scale": -450}; G = [77.5, 79, 79.6, 80, 80.2, 80.3, 80.4, 80.5, 80.6, 80.7, 80.8, 81]
def one(a):
    run, s = a; n, kv = s.split(":", 1); v = dict(BASE); v.update({k: float(x) for k, x in (z.split("=") for z in kv.split(",") if z)}); F0 = list(sf.FREL)
    if "pf" in v: h = v.pop("pf"); sf.FREL[:] = [(q[0], q[1], h, *q[3:]) if q[0] in ("P0", "P1") else q for q in sf.FREL]
    if "lf" in v: h = v.pop("lf"); sf.FREL[:] = [(q[0], q[1], q[2] + h, *q[3:]) if q[0] in ("ES", "PT") else q for q in sf.FREL]
    D = sf.prep(run); D["STEP"] = sorted([(t, k, 0.0) for k, t in ss.REP.items()] + ss.AR); q = sf.simulate(D, v, 81.3); sf.FREL[:] = F0
    if "o" not in q: return n + " " + str(q)[:150]
    o = q["o"]; r = o[:, 0]; c = lambda b: o[:, sf.COL.index(b)]; w = (r > 79.8) & (r < 81.2); f = lambda y, d=0: " ".join(f"{np.interp(x, r, y):6.{d}f}" for x in G); m = sf.marks(r, o[:, 1], {b: c(b) for b in ("WAN", "MAD", "CAT", "N", "FR")})
    x = o[:, 1]; e = x[(r > 80.2) & (r < 81.2)].max(); return f"{sf.line(n, m, o[:, 2], r)[:150]}  export {e:.0f}\n   MAD {f(c('MAD'))}\n   WAN {f(c('WAN'))}\n   f   {f(o[:, 2], 2)}"
if __name__ == "__main__":
    C, K, F, E = p.rd("targets_fig4-90.csv"), p.rd("targets_fig3-7b.csv"), p.rd("targets_fig1-10.csv"), p.rd("targets_fig4-91.csv"); f = lambda t, y, d=0: " ".join(f"{np.interp(x, t[np.isfinite(y)], y[np.isfinite(y)]):6.{d}f}" for x in G)
    print("r       " + " ".join(f"{x:6.1f}" for x in G) + f"\nmeasured La Cereal / Carmona / f / flow\n   MAD {f(C['t_sim_s'], C['V_lacereal_kV'])}\n   CAR {f(K['t_sim_s'], K['Vmax_400kV'])}\n   f   {f(F['t_sim_s'], F['f_iberia_Hz'], 2)}\n   PFR {f(E['t_sim_s'], E['P_pmu_MW'] - 1000)}")
    with ProcessPoolExecutor(4) as ex:
        for l in ex.map(one, [(sys.argv[1], s) for s in sys.argv[2:]]): print(l)
