r"""RES-terminal vs 400 kV bus voltage change from a PSCAD pair (RUNLOG S34 sec 180).

Why: v46 (capacitor-bank OV trip) lost the RES cascade in PSCAD while the twin kept it. The twin moves each aggregate's relay
voltage (VDF) by the 400 kV bus change only; in PSCAD the RES terminal voltage fell ~3x more than the bus when the DSO shunts
tripped. This measures, per zone aggregate, dVDF / dVbus (variant - base) in a window after the trips.
usage: python iberia_eq\pscad\captrip_vdf.py <base rec> <base build> <var rec> <var build> <r0> <r1>
"""
import os, sys
import numpy as np
from legacy_out import load
from pmu import pmu
from res_loss import instances
R = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs")
BUS = {"A1_WAN": "WAN", "A2_BAD": "BAD", "A3_CAC": "CAC", "A4_SCE": "SCE", "A5_GRA": "GRA", "A6_CYL": "CYL", "A7_VAL": "VAL",
       "A7b_SE_R12": "SE", "A8_PTS": "PT_S", "A9_ARA": "ARA"}
br, bb, vr, vb, r0, r1 = sys.argv[1:7]; r0, r1 = float(r0), float(r1)
def get(rec, build):
    t, c = load(os.path.join(R, rec), "v2"); r = t - 12; out = {}
    for ch, nm, sb in instances(build):
        if nm not in BUS: continue
        b = BUS[nm]; p = pmu(t, c[f"V_{b}[1]"], c[f"V_{b}[2]"], c[f"V_{b}[3]"], cycles=3)
        out[nm] = (r, np.asarray(c[ch + ":VDF"], float), p["t"] - 12, p["V"] / 400)
    return out
B, V = get(br, bb), get(vr, vb); tt = np.arange(r0, r1, 0.01)
print(f"# {vr} - {br}, r {r0}-{r1}: mean dVbus [pu of 400 kV], mean dVDF [pu], ratio")
for nm in BUS:
    if nm not in B or nm not in V: continue
    f = lambda d, i, j: np.interp(tt, d[i], d[j])
    dvb = f(V[nm], 2, 3) - f(B[nm], 2, 3); dvd = f(V[nm], 0, 1) - f(B[nm], 0, 1)
    print(f"{nm:11s} dVbus {dvb.mean():+.4f}  dVDF {dvd.mean():+.4f}  ratio {dvd.mean() / dvb.mean() if abs(dvb.mean()) > 1e-4 else float('nan'):5.2f}")
