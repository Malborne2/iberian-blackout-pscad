"""Independent audit: extreme machine and converter states at the start and end of a record (0.5 s means), read with the run's own case.
usage: python iberia_eq/audit/run_extremes.py <run> [...]   (env PSCAD_RUNS, PSCAD_CASES)"""
import os, re, sys, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pscad")); from legacy_out import load
R, C = os.environ["PSCAD_RUNS"], os.environ["PSCAD_CASES"]
for run in sys.argv[1:]:
    try:
        w = [l for l in open(f"{R}/{run}/run.log", encoding="utf-8", errors="replace") if "work:" in l][-1]; case = C + "/" + re.split(r"[\\/]", w.split("work:")[1].split()[0])[-1]; B = case + "/v2.gf81_x86/"
        fs = re.sub(r"&\s*\n\s*&", "", open(B + "Main.f", encoding="latin-1").read()); mp = __import__("rec_order").mp(f"{R}/{run}", os.path.dirname(os.path.dirname(B))); t, c = load(f"{R}/{run}", "v2"); r = t - 12
        g = lambda n, d: list(zip([[v.strip() for v in x.split(",")] for x in re.findall(rf"CALL {n}\((.*?)\)\s*\n", fs, flags=re.S)], dict.fromkeys(re.findall(rf'Path="Main\(0\)\\({d}\(\d+\)):', mp))))
        for a in (r[0] + .5, r[-1] - .5):
            m = abs(r - a) < .25; q = lambda n: float(c[n][m].mean()); U = [(x, u) for x, u in g("SyncUnitDyn", "SyncUnit") if float(x[1]) < 5000]
            pm = max((q(u + ":TMECH"), x[6]) for x, u in U); app = max((np.hypot(q(u + ":POUT"), q(u + ":QOUT")), x[6]) for x, u in U); qm = min((q(u + ":QOUT"), x[6]) for x, u in U); ef = min((q(u + ":EFD0ch"), x[6]) for x, u in U); ex = max((q(u + ":EFD0ch"), x[6]) for x, u in U)
            sq = sum(q(u + ":QOUT") * float(x[1]) for x, u in U); n = sum(abs(q(u + ":Wspd") / 2 / np.pi - 50) > .5 for x, u in U); tr = [x for x, u in g("RES_PlantDyn", "RES_Plant") if q(u + ":TRIP") > .5]
            print(f"{run:26s} r{a:6.1f} | Pmec max {pm[0]:.2f} (P0 {pm[1]}) | S max {app[0]:.2f} ({app[1]}) | Q min {qm[0]:+.2f} ({qm[1]}) sum {sq:+.0f} Mvar | Efd {ef[0]:.2f} ({ef[1]}) to {ex[0]:.2f} ({ex[1]}) | off-speed units {n} | plants tripped {len(tr)}")
    except Exception as e: print(run, "failed:", type(e).__name__, str(e)[:120])
