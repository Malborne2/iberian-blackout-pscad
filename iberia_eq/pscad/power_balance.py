"""Iberian active power balance of PSCAD stage-C records, change since r 76.35 [MW] (RUNLOG sec 175, claude-paper).
usage: python power_balance.py <run> [<run> ...]    AC import (PFR), RES output, Iberian machines, Morocco (unit P), pumps; load = the rest (loads, losses, HVDC).
Machine electrical output includes the energy from inertia."""
import os, re, sys, numpy as np; from legacy_out import load; import res_loss
T = [76.35, 77, 77.5, 78, 78.5, 79, 79.25, 79.5, 79.75, 80, 80.2]; R, W = os.environ["PSCAD_RUNS"], os.environ["PSCAD_CASES"]
for run in sys.argv[1:]:
    os.environ["PSCAD_RUNROOT"] = W; t, c = load(f"{R}/{run}", "v2"); r = np.asarray(t, float) - 12; n = max(1, round(.06 / np.median(np.diff(r)))); s = lambda x: np.convolve(np.asarray(x, float)[:len(r)], np.ones(n) / n, "same"); b = f"{W}/{res_loss.build_of(run)}/v2.gf81_x86"
    F = re.sub(r"&\s*\n\s*&", "", open(b + "/Main.f", encoding="latin-1").read()); cl = lambda d: [[v.strip() for v in q.split(",")] for q in re.findall(rf"CALL {d}\((.*?)\)\s*\n", F, flags=re.S)]; mp = open(b + "/v2.map", encoding="latin-1").read()
    od = lambda d: list(dict.fromkeys(re.findall(rf'Path="Main.0..({d}.\d+.):', mp))); g = dict(IB=0, MA=0, PU=0, CE=0); G = dict(IB=0, MA=0)
    for d in ("SyncUnit", "PumpUnit"):
        for u, v in zip(od(d), cl(d + "Dyn")):
            S = float(v[1]); k = "PU" if d[0] == "P" else "CE" if S > 4e4 else "MA" if S == 5556 else "IB"; g[k] = g[k] + s(c[u + ":POUT"]) * S
            if k in G: G[k] = G[k] + s(c[u + ":TMECH"]) * S
    pr = s(sum((c[u + ":VD"] * c[u + ":ID"] + c[u + ":VQ"] * c[u + ":IQ"]) * float(v[3]) for u, v in zip(od("RES_Plant"), cl("RES_PlantDyn")))); rows = {"AC import from France": -s(c["PFR"]), "RES output": pr, "Iberian machines, electrical": g["IB"], "  of which turbines": G["IB"], "Morocco unit": g["MA"], "pumps (P)": g["PU"]}
    rows["load, losses, HVDC (rest)"] = rows["AC import from France"] + pr + g["IB"] + g["MA"] + g["PU"]; print(f"\n{run}\n{'r':30s}" + "".join(f"{x:8.2f}" for x in T))
    for k, x in rows.items(): y = np.interp(T, r, x); print(f"{k:30s}" + "".join(f"{a - y[0]:8.0f}" for a in y) + f"   (start {y[0]:.0f})")
