"""Independent audit: angle of every machine relative to the largest Spanish unit group (integral of the speed difference) and the
share of released kinetic energy, over a window. usage: python iberia_eq/audit/unit_angles.py <record dir> <case folder> <ref unit> <r0> <r,r,...>"""
import os, re, sys, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pscad")); from legacy_out import load
rec, case, ref, r0 = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]); rs = [float(x) for x in sys.argv[5].split(",")]; t, c = load(rec, "v2"); r = t - 12; B = case + "/v2.gf81_x86/"
fs = re.sub(r"&\s*\n\s*&", "", open(B + "Main.f", encoding="latin-1").read()); mp = open(B + "v2.map", encoding="latin-1").read()
U = list(zip([[v.strip() for v in x.split(",")] for x in re.findall(r"CALL SyncUnitDyn\((.*?)\)\s*\n", fs, flags=re.S)], dict.fromkeys(re.findall(r'Path="Main\(0\)\\(SyncUnit\(\d+\)):', mp))))
w = {x[0]: np.asarray(c[u + ":Wspd"], float) for x, u in U}; dt = np.gradient(t); k0 = np.searchsorted(r, r0)
print("angle change since r", r0, "relative to", ref, "[deg] at r", rs)
for x, u in U:
    d = np.cumsum((w[x[0]] - w[ref]) * dt); d = np.degrees(d - d[k0]); print(f"  {x[0]:6s} P0 {float(x[6]):6.0f}: " + " ".join(f"{d[min(np.searchsorted(r, a), len(r) - 1)]:7.0f}" for a in rs))
