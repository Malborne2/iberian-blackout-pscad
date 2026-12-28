"""Optimiser for the whole France exchange curve (RUNLOG sec 68, agent claude-paper). Swing model on record v80kgCfA12c with the PSCAD trips and the +400 MW correction fitted on it (checked on v80kgCfc and v80kgCf22A12c: 357-438 MW RMS).
Objective: RMS exchange error against Fig 4-91 over r 76.5-81.45 (the tie opens at 81.5; the DRS is not in the model) + 30 MW per kV that the WAN minimum lies below that of the record's own settings.
Parameters (all live in a stage C run): amp, r1, dur = size and time window of the net load steps (1 = 2,300 MW, 77.5-79.0); late = factor on the losses after r 80 (unlate); cew = path [ohm] (patched snapshot); ap = load P exponent.
usage: sep_opt.py <generations> <out.json> [fixed "key=val,..."] [seed]"""
import json, os, sys, time, numpy as np, curve_err as ce, swing_free as sf; from concurrent.futures import ProcessPoolExecutor
RUN = "v80kgCfA12c"; K = ["amp", "r1", "dur", "late", "cew", "ap"]; LO = np.array([.5, 77.0, .3, .5, 19, .8]); HI = np.array([1.9, 79.2, 2.5, 3.0, 25, 1.6]); X0 = np.array([1, 77.5, 1.5, 1, 24, 1.2]); D0 = None
F1 = ce.F1; ok = ce.ok; gm = np.arange(76.5, 81.45, .01); M = np.interp(gm, F1["t_sim_s"][ok], F1["P_pmu_MW"][ok]) - 1000
def init(): global D0; D0 = sf.prep(RUN); sf.FREL[:] = [f if f[0] != "MA" else (*f[:2], 49.6, *f[3:]) for f in sf.FREL]
def run(z, to=81.7):
    p = dict(zip(K, z)); D = dict(D0); g = D["g"]; i0 = int(np.searchsorted(g, 79.98)); R = []
    for x in D0["R"]:
        rf = x["rf"]
        if rf[i0] < .999: q = p["amp"] * (1 - rf[i0]) * np.clip((g - p["r1"]) / p["dur"], 0, 1); rf = np.maximum(0, 1 - q - p["late"] * np.where(np.arange(len(rf)) > i0, rf[i0] - rf, 0))
        R.append(dict(x, rf=rf))
    D["R"] = R; v = {"ff": 0, "ma": 49.6, "nl": 400, "ap": p["ap"], "cew": p["cew"]} if abs(p["cew"] - 24) > 1e-6 else {"ff": 0, "ma": 49.6, "nl": 400, "ap": p["ap"]}
    if "cew" in v: v["T.cew"] = v.pop("cew")
    return sf.simulate(D, v, to).get("o")
def score(z):
    try: o = run(z)
    except Exception: return 9e3, 0.0, None
    if o is None or o[-1, 0] < 81.45: return 9e3, 0.0, None
    e = float(np.sqrt(np.mean((np.interp(gm, o[:, 0], o[:, 1]) - M) ** 2))); w = (o[:, 0] > 79.8) & (o[:, 0] < 81.2); return e, float(o[w, sf.COL.index("WAN")].min()), None
if __name__ == "__main__":
    n, out = int(sys.argv[1]), sys.argv[2]; fx = {k: float(v) for k, v in (q.split("=") for q in (sys.argv[3] if len(sys.argv) > 3 else "").split(",") if q)}; rng = np.random.default_rng(int(sys.argv[4]) if len(sys.argv) > 4 else 1); fix = np.array([k in fx for k in K]); m = np.array([fx.get(k, x) for k, x in zip(K, X0)]); s = np.where(fix, 0, .22 * (HI - LO)); H = []; W0 = None; t0 = time.time()
    with ProcessPoolExecutor(4, initializer=init) as ex:
        for G in range(n):
            Z = [np.clip(m + s * rng.standard_normal(6), LO, HI) for _ in range(12)]; Z[0] = m.copy() if G == 0 else np.array(H[0][1]); r = list(ex.map(score, Z)); W0 = r[0][1] if W0 is None else W0
            H += [(e + 30 * max(0, W0 - w), list(map(float, z)), e, w) for z, (e, w, _) in zip(Z, r)]; H.sort(key=lambda h: h[0]); B = np.array([h[1] for h in H[:5]]); m = B.mean(0); s = np.where(fix, 0, .5 * s + .6 * B.std(0) + .01 * (HI - LO))
            print(f"gen {G} {time.time() - t0:.0f} s best {H[0][0]:.0f} (err {H[0][2]:.0f}, WAN {H[0][3]:.0f}) " + " ".join(f"{k}={v:.2f}" for k, v in zip(K, H[0][1])), flush=True); json.dump(H[:20], open(out, "w"))
