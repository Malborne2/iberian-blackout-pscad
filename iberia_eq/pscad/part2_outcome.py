"""Outcome of finished Part II runs (PART2_PLAN_V2 definitions). usage: python part2_outcome.py <run> [<run> ...]
Median of the SyncUnit speeds (report time r = t - 12) and the AC tie PFR."""
import os, sys, numpy as np, legacy_out as L
for run in sys.argv[1:]:
    t, C = L.load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"), run), "v2"); r = t - 12
    f = np.median(np.array([v for n, v in C.items() if "SyncUnit(" in n and n.endswith(":Wspd")]), axis=0) / (2 * np.pi); pfr = C[[n for n in C if n.split(":")[-1].startswith("PFR")][0]]
    low = r[(r > 77) & (f < 47.5)]; end = r > r[-1] - 5
    out = "collapsed" if len(low) else "prevented?" if r[-1] >= 129.5 and f[-1] > 49.0 and np.ptp(f[end]) < 0.1 else "not settled"
    d = sorted((float(r[1 + np.flatnonzero(np.diff(v) < -0.005)[0]]), n.split(":")[0]) for n, v in C.items() if n.endswith(":STGSH") and (np.diff(v) < -0.005).any())
    trips = f"first share drop r {d[0][0]:.2f} ({d[0][1]}), {len(d)} plants drop" + ("; Badajoz 4a r %.2f" % dict((k, x) for x, k in d)["RES_Plant(3)"] if "RES_Plant(3)" in dict((k, x) for x, k in d) else "") if d else "no share drop"
    print(f"{run}: {out}; end r {r[-1]:.1f}, f end {f[-1]:.3f} Hz, f min {f[r > 77].min():.3f}, last 5 s swing {np.ptp(f[end]):.3f} Hz, PFR end {pfr[end].mean():.0f}"
          + (f", below 47.5 from r {low[0]:.2f}" if len(low) else "") + "; " + trips)
