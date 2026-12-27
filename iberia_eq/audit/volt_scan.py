"""Independent audit: line voltage RMS [kV] of every bus (three instantaneous phase voltages) against Fig 2-4 zone targets.
usage: python iberia_eq/audit/volt_scan.py <record dir> <r,r,...>"""
import os, sys, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pscad")); from legacy_out import load
VT = {"GRA": 412, "WAN": 413, "BAD": 412, "CAC": 406, "SCE": 417, "MAD": 405, "CYL": 405, "NW": 405, "N": 409, "ARA": 410, "CAT": 400, "VAL": 413, "SE": 408, "PT_N": 398, "PT_S": 401, "CAR": 410.3}
rec, rs = sys.argv[1], [float(x) for x in sys.argv[2].split(",")]; t, c = load(rec, "v2"); r = t - 12
print("bus target | " + " ".join(f"r{a:g}" for a in rs) + "  (difference to target at the first time)")
for b in sorted({k[2:-3] for k in c if k.startswith("V_") and k.endswith("[1]")}):
    o = []
    for a in rs:
        m = (r >= a) & (r < a + .1); o.append(float(np.sqrt(sum(np.asarray(c[f"V_{b}[{i}]"][m], float) ** 2 for i in (1, 2, 3)).mean())))
    print(f"{b:12s} {VT.get(b, 0):6.1f} | " + " ".join(f"{x:6.1f}" for x in o) + (f"  {o[0] - VT[b]:+.1f}" if b in VT else ""))
