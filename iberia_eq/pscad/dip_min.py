r"""Dip and separation summary of stage-C records (RUNLOG S34 sec 208): minima of MAD / CAT in both swings, RMS of the Madrid hub against the La Cereal PMU ([FR] Fig 4-90)
r 79.5-82.5, France separation, units off the median speed. usage: python iberia_eq\pscad\dip_min.py <run> [<run> ..]   (env PSCAD_RUNS)"""
import csv, os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); from legacy_out import load; from pmu import pmu
L = np.array([(float(q["t_sim_s"]), float(q["V_lacereal_kV"])) for q in csv.DictReader(open(os.path.join(H, "..", "..", "data", "targets_fig4-90.csv"), encoding="utf-8")) if q.get("V_lacereal_kV")])
for run in sys.argv[1:]:
    t, c = load(os.path.join(os.environ["PSCAD_RUNS"], run), "v2"); r = t - 12; o = []
    for b in ("MAD", "CAT"):
        p = pmu(t, *(c[f"V_{b}[{k}]"] for k in (1, 2, 3)), cycles=3); q, v = np.asarray(p["t"]) - 12, np.asarray(p["V"])
        for a, e in ((79.3, 81.0), (81.0, 81.9)): m = (q > a) & (q < e); i = v[m].argmin(); o.append(f"{b} {v[m].min():.0f}@{q[m][i]:.2f}")
        if b == "MAD": g = np.arange(79.5, 82.5, .01); o.append("rms vs La Cereal %.1f" % np.sqrt(np.mean((np.interp(g, q, v) - np.interp(g, L[:, 0], L[:, 1])) ** 2)))
    m = (r > 82.0) & (r < 83.0); F = {k: c[k][m].mean() / (2 * np.pi) for k in c if k.startswith("SyncUnit(") and k.endswith(":Wspd")}; md = np.median(list(F.values())); k = np.flatnonzero(c["BRKFR"] > .5)
    print(f"{run:11s}", " | ".join(o), "| BRKFR %.2f" % (r[k[0]] if len(k) else np.nan), "| slipping", [f"{a[8:-5]} {f:.1f}Hz" for a, f in F.items() if abs(f - md) > .6 and not 49.0 < f < 50.2])
