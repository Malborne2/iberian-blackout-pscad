"""Separation from France: swing model to r 82, plants at the report's times (RUNLOG sec 68, agent claude-paper). Keys of swing_free.py, rec=1 (default for Cf records): area and plant trips as recorded in PSCAD; plus late=s: factor on the clock-driven losses after r 80 (unlate in PSCAD).
usage: sep_screen.py <run> "name:key=val,.." ...     The DRS is not modelled: read the time of the second export peak (measured 81.35) and the zero crossing before it (81.2)."""
import sys, numpy as np, curve_err as ce, swing_free as sf, swing_free_steps as ss; from concurrent.futures import ProcessPoolExecutor
G = [77.5, 78.5, 79, 79.6, 80, 80.25, 80.5, 80.75, 81, 81.25, 81.5, 81.75]
def one(a):
    run, s = a; n, kv = s.split(":", 1); v = {"ff": 0, "ma": 49.6, "nl": 0 if "Cf" in run else 2300, "ap": 1.2, "res": 1.0, "p.scale": 0}; v.update({k: float(x) for k, x in (z.split("=") for z in kv.split(",") if z)}); F0 = list(sf.FREL); sf.FREL[:] = [f if f[0] != "MA" else (*f[:2], v["ma"], *f[3:]) for f in sf.FREL]
    D = sf.prep(run); late = v.pop("late", 1.0); i0 = int(np.searchsorted(D["g"], 79.98))
    for x in D["R"]: x["rf"] = np.where(np.arange(len(x["rf"])) > i0, np.maximum(0, x["rf"] - (late - 1) * (x["rf"][i0] - x["rf"])), x["rf"])
    rec = v.pop("rec", 1.0 if "Cf" in run else 0.0); D["STEP"] = None if rec else sorted([(t, k, 0.0) for k, t in ss.REP.items()] + ss.AR); q = sf.simulate(D, v, 81.9); sf.FREL[:] = F0; o = q.get("o")
    if o is None or len(o) < 200: return f"{n}: {str(q)[:200]}"
    r, y, W = o[:, 0], o[:, 1], o[:, sf.COL.index("WAN")]; zc = [round(float(r[i]), 2) for i in np.flatnonzero(np.diff(np.sign(y))) if r[i] > 78]; w = r > 80.9
    e = ce.err(r, y); rr = D["g"]; m_ = (r > 76.5) & (r < min(r[-1], 81.5)); vs = np.sqrt(np.mean((y[m_] - np.interp(r[m_], rr, D["pf"])) ** 2)); vw = np.sqrt(np.mean((W[m_] - np.interp(r[m_], rr, D["rec"]["WAN"])) ** 2))
    k = (r > 79) & (r < 80.4); return f"ERR {e['all']:5.0f} / {e['swing']:5.0f} MW, against the record {vs:4.0f} MW, WAN {vw:.1f} kV | "+f"{n:22s} import {-y[k].min():5.0f} @{r[k][y[k].argmin()]:.2f} zeros {zc} 1st export {y[(r > 80) & (r < 81)].max():5.0f} 2nd {y[w].max():5.0f} @{r[w][y[w].argmax()]:.2f} WAN min {W[(r > 79.8) & (r < 81)].min():.0f}\n     f " + " ".join(f"{np.interp(x, r, o[:, 2]):6.2f}" for x in G)
if __name__ == "__main__":
    print("measured: import 4750 @79.6 zeros [80.28, 80.73, 81.20] 1st 4600 2nd 4930 @81.35 | f 80.75 / 81 = 48.8 / 48.52"); print("     r " + " ".join(f"{x:6.2f}" for x in G))
    with ProcessPoolExecutor(3) as ex: [print(l, flush=True) for l in ex.map(one, [(sys.argv[1], s) for s in sys.argv[2:]])]
