"""Second separation optimiser (RUNLOG sec 72, agent claude-paper): starts from a PSCAD run whose trips are recorded (default v80kgS5c, model error 482 MW) and moves WHEN power is lost as well as how much.
Parameters: amp, r1, dur = net load steps (1 = as in the base run, 3,060 MW); late = losses after r 80 (1 = as in the base run); dB, dC = shift [s] of the first Badajoz / Caceres area step; d3 = shift of all area steps after r 80; ma = opening of the Morocco tie [r]; cew = path to France [ohm]. D3=ws: d3 moves only WAN and SCE. D3A: d3 moves the area steps after this time. CEW: path of the base run. NL=-200: calibrated in RUNLOG sec 81 (400 before, with a wrong Moroccan PSS limit).
Objective: RMS exchange error r 76.5-81.45 against Fig 4-91 (report's own simulation: 835 MW in this window) + 30 MW per kV that the WAN minimum lies below the base run's.
usage: sep_opt2.py <generations> <out.json> ["key=val,..." fixed] [seed] | sep_opt2.py eval "key=val,..." ..."""
import json, os, sys, time, numpy as np, curve_err as ce, swing_free as sf; from concurrent.futures import ProcessPoolExecutor
RUN = os.environ.get("BASE", "v80kgS5c"); D3ALL = ("A1_WAN", "A2_BAD", "A3_CAC", "A4_SCE", "A5_GRA", "A6_CYL", "A7_VAL", "A7b_SE_R12", "A8_PTS", "A9_ARA"); R1, DUR = 77.84, 1.5
C0 = float(os.environ.get("CEW", "24")); K = ["amp", "r1", "dur", "late", "dB", "dC", "d3", "ma", "cew"]; X0 = np.array([1, 77.84, 1.5, 1, 0, 0, 0, float(os.environ.get("MA", "79.82")), C0]); LO = np.array([.3, 77.3, .3, .3, -.5, -.5, -1.1, 79.5, 18]); HI = np.array([1.8, 79.6, 2.5, 4, 1.3, 9, .5, 80.5, 26]); D0 = None
gm = np.arange(76.5, 81.45, .01); M = np.interp(gm, ce.F1["t_sim_s"][ce.ok], ce.F1["P_pmu_MW"][ce.ok]) - 1000
def init(): global D0; D0 = sf.prep(RUN)
def shift(g, s, a, b, d):                                         # moves the steps of the share that lie in r a..b by d seconds
    ds = np.diff(s, prepend=s[0]); w = (g > a) & (g < b); m = np.where(w, ds, 0); keep = np.cumsum(ds - m); return s[0] + keep + np.interp(g - d, g, np.cumsum(m))
def run(z, to=81.7):
    p = dict(zip(K, z)); D = dict(D0); g = D["g"]; i0 = int(np.searchsorted(g, 79.98)); R = []
    for x in D0["R"]:
        rf, sh = x["rf"], x["sh"]
        if rf[i0] < .999: rf = np.maximum(0, 1 - p["amp"] * (1 - rf[i0]) * np.clip((g - p["r1"]) / p["dur"], 0, 1) - p["late"] * np.where(np.arange(len(rf)) > i0, rf[i0] - rf, 0))
        if x["name"] in ("A2_BAD", "A3_CAC"): sh = shift(g, sh, 78.8, 80.0, p["dB" if x["name"] == "A2_BAD" else "dC"])
        if x["name"] in (("A1_WAN", "A4_SCE") if os.environ.get("D3") == "ws" else D3ALL): sh = shift(g, sh, float(os.environ.get("D3A", "80.45")), 82.5, p["d3"])
        R.append(dict(x, rf=rf, sh=sh))
    D["R"] = R; D["tma"] = p["ma"]; v = {"ff": 0, "nl": float(os.environ.get("NL", "-200")), "ap": float(os.environ.get("AP", "1.2")), "marec": 1}
    if abs(p["cew"] - C0) > 1e-6: v["T.cew"] = p["cew"]              # path to France [ohm], base 24
    return sf.simulate(D, v, to).get("o")
def score(z):
    try: o = run(z)
    except Exception as e: return 9e3, 0.0
    if o is None or o[-1, 0] < 81.45: return 9e3, 0.0
    w = (o[:, 0] > 79.5) & (o[:, 0] < 81.2); return float(np.sqrt(np.mean((np.interp(gm, o[:, 0], o[:, 1]) - M) ** 2))), float(o[w, sf.COL.index("WAN")].min())
if __name__ == "__main__":
    pz = lambda s: {k: float(v) for k, v in (q.split("=") for q in s.split(",") if q)}
    if sys.argv[1] == "eval":
        Z = [np.array([pz(s).get(k, x) for k, x in zip(K, X0)]) for s in sys.argv[2:]]
        with ProcessPoolExecutor(4, initializer=init) as ex: [print(f"{s:60s} err {e:5.0f} WAN {w:.0f}", flush=True) for s, (e, w) in zip(sys.argv[2:], ex.map(score, Z))]
        sys.exit()
    n, out = int(sys.argv[1]), sys.argv[2]; fx = pz(sys.argv[3] if len(sys.argv) > 3 else ""); rng = np.random.default_rng(int(sys.argv[4]) if len(sys.argv) > 4 else 1); fix = np.array([k in fx for k in K]); m = np.array([fx.get(k, x) for k, x in zip(K, X0)]); s = np.where(fix, 0, .2 * np.minimum(HI - LO, 6)); H = []; W0 = None; t0 = time.time()
    with ProcessPoolExecutor(4, initializer=init) as ex:
        for G in range(n):
            Z = [np.clip(m + s * rng.standard_normal(len(K)), LO, HI) for _ in range(16)]
            if G == 0: Z[0] = m.copy()
            r = list(ex.map(score, Z)); W0 = r[0][1] if W0 is None else W0; H += [(e + 30 * max(0, W0 - w), list(map(float, z)), e, w) for z, (e, w) in zip(Z, r)]; H.sort(key=lambda h: h[0]); B = np.array([h[1] for h in H[:6]]); m = B.mean(0); s = np.where(fix, 0, .55 * s + .5 * B.std(0) + np.array([.01, .02, .02, .03, .02, .02, .01, .01, .05]))
            print(f"gen {G} {time.time() - t0:.0f} s best {H[0][0]:.0f} (err {H[0][2]:.0f}, WAN {H[0][3]:.0f}) " + " ".join(f"{k}={v:.2f}" for k, v in zip(K, H[0][1])), flush=True); json.dump(H[:30], open(out, "w"))
