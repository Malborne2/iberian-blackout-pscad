"""Where does swing_free.py leave its PSCAD record? Usage: swing_free_check.py <run> [--var key=val,...] ; prints flow, voltages, frequency, renewable output, unit P/Q at a time list (model | record)."""
import argparse, sys, os, numpy as np
import swing_free as sf
from legacy_out import load
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--var", default=""); ap.add_argument("--at", default="76.35,76.6,77,77.5,78,78.5,79,79.4,79.7,80"); A = ap.parse_args()
D = sf.prep(A.run); var = {k: float(v) for k, v in (z.split("=") for z in A.var.split(",") if z)}
q = sf.simulate(D, var, max(float(x) for x in A.at.split(",")) + .1); o = q["o"]; at = [float(x) for x in A.at.split(",")]; g = D["g"]
t, c = load(os.path.join(os.environ["PSCAD_RUNS"], A.run), "v2"); r = t - 12; S = {z["name"]: z["Sbase"] for z in D["R"]}
import re
case = os.path.join(os.environ["PSCAD_CASES"], sf.case_of(A.run)); mp = open(case + "/v2.gf81_x86/v2.map", encoding="latin-1").read(); od = list(dict.fromkeys(re.findall(r'Path="Main\(0\)\\(RES_Plant\(\d+\)):', mp)))
res = sum((c[u + ":VD"] * c[u + ":ID"] + c[u + ":VQ"] * c[u + ":IQ"]) * z["Sbase"] for u, z in zip(od, D["R"]))
print("time     ", " ".join(f"{x:11.2f}" for x in at)); mo = lambda k: np.interp(at, o[:, 0], o[:, sf.COL.index(k)])
def row(n, a, b, f="{:5.0f}|{:5.0f}"): print(f"{n:9s}", " ".join(f"{f.format(x, y):>11s}" for x, y in zip(a, b)))
row("PFR", mo("PFR"), np.interp(at, g, D["pf"])); row("RES", mo("RES"), np.interp(at, r, np.convolve(res, np.ones(20) / 20, "same")))
row("f", mo("f"), np.interp(at, g, D["f"]), "{:.2f}|{:.2f}")
for b in ("WAN", "MAD", "CAT", "N", "FR", "SE"): row(b, mo(b), np.interp(at, g, D["rec"][b]))
if "U" in q:
    ul = list(dict.fromkeys(re.findall(r'Path="Main\(0\)\\(SyncUnit\(\d+\)):', mp))); 
    for i, u in enumerate(ul):
        for ch, j in (("POUT", 0), ("QOUT", 1), ("TMECH", 2)):
            row(D["U"][i]["lab"] + ch[0], np.interp(at, o[:, 0], q["U"][:, i, j]), np.interp(at, r, np.convolve(c[u + ":" + ch], np.ones(20) / 20, "same")), "{:.2f}|{:.2f}")
if "RQ" in q:
    tot = np.zeros((2, len(at)))
    for i, (u, z) in enumerate(zip(od, D["R"])):
        rq = np.interp(at, r, np.convolve((c[u + ":VD"] * c[u + ":IQ"] - c[u + ":VQ"] * c[u + ":ID"]) * z["Sbase"], np.ones(20) / 20, "same")); mq = np.interp(at, o[:, 0], q["RQ"][:, i]); tot += [mq, rq]
        row("Q" + z["name"][:8], mq, rq)
    row("Qplants", *tot)
