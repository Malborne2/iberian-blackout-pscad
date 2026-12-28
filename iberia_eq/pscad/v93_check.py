r"""Gate after stage B of the cold chain v93 (paper 2026-12-28): r 0 to 1. France export 280-500 MW (target 390), Carmona 410.3 +/- 2 kV, no Iberian unit
mechanical power above 1.0 pu or below -0.02, N 700-820 MW, CAT 480-590 MW, SCE 980-1090 MW. Also checks the built case against v80: two labels, V0 moved by at
most 0.00002, the area plants at Trel 0.04. Exit 1 (B1 does not start) otherwise, with power per unit.   usage: python v93_check.py"""
import json, math, os, sys
import xml.etree.ElementTree as ET
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ.setdefault("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs")
from legacy_out import load
from pmu import pmu
import trim_calc
R = os.environ["PSCAD_RUNS"]; W = r"C:\PSCAD_work\claude-main"
NAME = sys.argv[1] if len(sys.argv) > 1 else "v93"      # v94 uses the same limits (paper 2026-12-28)
run = NAME + "b1" if os.path.isdir(os.path.join(R, NAME + "b1")) else NAME + "b"
t, c = load(os.path.join(R, run), "v2"); r = t - 12; m = (r >= 0) & (r < 1)
if not m.any() or r[-1] < 0.99: sys.exit(f"{run}: record ends at r {r[-1]:.2f}, r 0-1 not covered")
g = np.arange(0.05, 0.95, 0.005); p = pmu(t, *(c[f"V_CAR[{k}]"] for k in (1, 2, 3)), cycles=3)
pfr = float(c["PFR"][m].mean()); car = float(np.interp(g, p["t"] - 12, p["V"]).mean())
u, _ = trim_calc.units(run, os.path.join(W, NAME))
NEW = json.load(open(os.path.join(HERE, f"catsplit_lf_{NAME}.json"), encoding="utf-8"))
bus = {}; out = []
for k, v in sorted(u.items()):
    b = [n for n, s in NEW.items() if abs(math.radians(s["va"]) - float(k[3])) < 3e-6]; b = b[0] if len(b) == 1 else "CE"
    bus[b] = bus.get(b, 0.0) + v[0]; x = v[0] / k[0]; bad_u = k[0] < 40000 and not -0.02 <= x <= 1.0
    print(f"  {b:6s} S {k[0]:7.1f} P0 {k[1]:7.1f} V0 {k[2]}: {v[0]:7.0f} MW {x:+.3f} pu{'  OUTSIDE' if bad_u else ''}")
    if bad_u: out.append(k)
lim = {"N": (700, 820), "CAT": (480, 590), "SCE": (980, 1090)}
print(f"  France (PFR) {pfr:.1f} MW (280 to 500)\n  Carmona {car:.2f} kV (410.3 +/- 2)\n  units outside -0.02 to 1.0 pu: {len(out)}")
bad = bool(out) or not 280 <= pfr <= 500 or abs(car - 410.3) > 2
for n, (lo, hi) in lim.items():
    ok = lo <= bus.get(n, 0) <= hi; bad = bad or not ok; print(f"  {n} {bus.get(n, 0):.0f} MW ({lo} to {hi}){'' if ok else '  OUTSIDE'}")
def pars(case): return [(d.get("name"), u_.get("defn"), u_.get("x"), u_.get("y"), {q.get("name"): q.get("value") for q in u_.iter("param")})
                        for d in ET.parse(os.path.join(W, case, "v2.pscx")).getroot().iter("Definition") if d.get("name") in ("Main", "RES_Plant") for u_ in d.iter("User")]
A, B = ({x[:4]: x[4] for x in pars(k)} for k in ("v80", NAME))
lab = [(k, A[k]["Name"], B[k]["Name"]) for k in B if k in A and str(k[1]).endswith("datalabel") and A[k].get("Name") != B[k].get("Name")]
dv = max((abs(float(B[k]["V0"]) - float(A[k]["V0"])) for k in B if k in A and str(k[1]).endswith(("SyncUnit", "PumpUnit"))), default=9)
trel = sum(1 for k in B if str(k[1]).endswith("RES_Plant") and abs(float(B[k].get("Trel", 0)) - 0.04) < 1e-9 and float(B[k]["Sbase"]) in
           (1902.22, 1536.67, 1541.67, 3988.89, 1421.11, 998.89, 2015.56, 1497.78, 2978.89, 1784.44))
print(f"  labels changed vs v80: {len(lab)} {[(x[1], x[2]) for x in lab]}\n  largest V0 change {dv:.5f}\n  area plants at Trel 0.04: {trel}")
bad = bad or len(lab) != 2 or any((a, b) != ("VDF", "VMF") for _, a, b in lab) or dv > 2.01e-5 or trel != 10
print(NAME.upper() + " CHECK " + ("FAIL" if bad else "PASS")); sys.exit(1 if bad else 0)
