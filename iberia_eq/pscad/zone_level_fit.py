r"""Zone stage-2 level that keeps a zone from tripping before a target time on a recorded stage-C path (RUNLOG S36 sec 17).

usage: python iberia_eq\pscad\zone_level_fit.py <run> ZONE=r_target [ZONE=r_target ...] [--tt 1.7]
Stage 2 (zone_stage2.py): VDF above Vt2 for Tt2 without a break. For each zone: the level L* = max over t <= r_target of the
minimum VDF over [t - Tt2, t] (any level above L* cannot trip before r_target on this path; at L* it trips at r_target if the path
reaches it). Also prints the built level (from zone_stage2's reader) and the trip time at L* + 0.05 kV. Valid only up to the first
trip on the path that the change would move.
"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
args = sys.argv[1:]; tt = 1.7
if "--tt" in args: i = args.index("--tt"); tt = float(args[i + 1]); del args[i:i + 2]
run, tg = args[0], dict(a.split("=") for a in args[1:])
sys.argv = ["zone_stage2.py", run, run, run]
import importlib.util
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "zone_stage2.py"), encoding="utf-8").read().split("def trip(")[0]
ns = {"__file__": os.path.join(os.path.dirname(os.path.abspath(__file__)), "zone_stage2.py")}; exec(src, ns)
r, V, S = ns["r"], ns["V"], ns["S"]; dt = ns["dt"]; n = max(1, int(round(tt / dt)))
ZS = {"A1_WAN": "WAN", "A2_BAD": "BAD", "A3_CAC": "CAC", "A4_SCE": "SCE", "A5_GRA": "GRA", "A6_CYL": "CYL", "A7_VAL": "VAL", "A7b_SE_R12": "SE", "A8_PTS": "PT_S", "A9_ARA": "ARA"}
for z, rt in tg.items():
    v, sb = V[z]; v = np.asarray(v, float)[:len(r)]; q = S[f"{float(sb):g}"]; built = float(q["Vt2"]) * 400 if "Vt2" in q else float("nan")
    from numpy.lib.stride_tricks import sliding_window_view as sw
    mn = sw(v, n).min(axis=1); te = r[n - 1:]; k = te <= float(rt); L = float(mn[k].max()) if k.any() else float("nan")
    j = np.flatnonzero(mn > L + 0.05); tr = float(te[j[0]]) if len(j) else None
    print(f"{z:11s} ({ZS.get(z, '?'):4s}) built {built:6.1f} kV | no trip before r {rt}: level > {L:6.2f} kV (= built {L - built:+.2f}) | at +0.05 trips r {tr}")
