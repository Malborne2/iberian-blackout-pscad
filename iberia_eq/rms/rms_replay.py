r"""Pre-event minute replay in the RMS twin (S31 sec 33): the build_v2.py --replay RES drivers on the twin.

usage: python iberia_eq\rms\rms_replay.py C:\PSCAD_work\v4b --design v4 --kqf -1 [--kpod 0.4] [--tend 35.5] [--t0 20] [--tw 5]
                                          [--ramp 270] [--e2scale 1.0] [--extra N:12.5:300 ...] [--out out_rp_v4b.npz]
Drivers, as build_v2.py (RUNLOG S30 sec 16 / 21), time map model = t0 + r / tw for report time r < 76 s:
  RRAMP  secondary-regulation set-point ramp of --ramp MW over r 0 -> 57 s, pro rata on every RES plant ([CA] p.88 less
         the 208 MW of events 2a/2b) [inf]: every group factor - ramp / P_all * ramp(r)
  E2     events 2a (north) and 2b (south) of [FR] Table 3-1 as MW steps at report times (N: 5, 9, 25, 29, 45, 49, 53 s;
         S: 9, 25, 29, 53 s), scaled by --e2scale; RF_g = 1 - RRAMP - sum(MW_step / P_g)
  --ramp-end r    end of the ramp in report seconds (default 57, build_v2; [FR] p.13: about 500 MW from 12:32:00 to 12:32:48)
  --dg MW         net load increase at r = 0 as a pro-rata reduction of all RES ([FR] Fig 1-8: 317 MW net load increase
                  assumed at 12:32:00; modelled as lost embedded generation, S31 sec 33)
  --extra g:r:MW  additional MW step on group g (N, S, O) at report time r (calibration only, documented as [fit])
  --pv on|off      rooftop PV voltage trips as build_v2 (MW per bus from build_<case>.out; band --pv-dv 3 15 kV above the
                  bus V at t0), updated every 10 ms through Sim.stop (S31 sec 34)
Not modelled here (yet): defence plans
(after 12:33:16), the BRKFR / HVDC events (use the tie / HVDC events of rms_sim for the cascade).
Groups as rms_sim.Sim.rgrp (= build_v2 RESGRP): N = CYL, ARA; S = BAD, BAD-TS, WAN, WAN-TS, GRA, CAC, SCE, SE; O = rest.
Writes the rms_sim .npz (plus RF_N / RF_S / RF_O) for replay_compare.py.
"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from case_v2 import load_case
from rms_sim import Sim

ap = argparse.ArgumentParser(); ap.add_argument("work"); ap.add_argument("--design", default="v4"); ap.add_argument("--kqf", type=float, default=0.0)
ap.add_argument("--kpod", type=float, default=0.4); ap.add_argument("--tend", type=float, default=35.5); ap.add_argument("--t0", type=float, default=20.0)
ap.add_argument("--tw", type=float, default=5.0); ap.add_argument("--ramp", type=float, default=270.0); ap.add_argument("--ramp-end", type=float, default=57.0)
ap.add_argument("--dg", type=float, default=0.0); ap.add_argument("--e2scale", type=float, default=1.0)
ap.add_argument("--pv", choices=("on", "off"), default="on")   # rooftop PV voltage trips as build_v2 (S31 sec 34)
ap.add_argument("--pv-dv", type=float, nargs=2, default=[3.0, 15.0])
ap.add_argument("--extra", nargs="*", default=[]); ap.add_argument("--out"); ap.add_argument("--dt", type=float, default=0.001)
a = ap.parse_args()
TC = 76.0
def MT(r): return a.t0 + r / a.tw if r < TC else a.t0 + TC / a.tw + (r - TC)
E2 = {"N": [(5, 2.57), (9, 27.51), (25, 19.21), (29, 78.05), (45, 0.59), (49, 14.49), (53, 31.92)],
      "S": [(9, 7.65), (25, 3.43), (29, 2.26), (53, 20.78)]}
for e in a.extra:
    g, r, mw = e.split(":"); E2.setdefault(g, []).append((float(r), float(mw)))

from design import apply_design_case, apply_design
C = load_case(a.work); apply_design_case(C, a.design)
sm = Sim(C, a.dt); sm.KPOD = a.kpod; sm.LOAD_KQF = a.kqf; apply_design(sm, a.design)
mw = np.array([r["mw"] for r in C["res"]]); PG = {g: mw[sm.rgrp == g].sum() for g in ("N", "S", "O")}; PALL = mw.sum()
print(f"RES groups MW {', '.join(f'{g} {v:.0f}' for g, v in PG.items())}; ramp {a.ramp} MW over {a.ramp_end} s; E2 x {a.e2scale}; dg {a.dg} MW at r = 0")
def rfg(t):
    f = {}
    rr = a.ramp / PALL * np.clip((t - MT(0)) / (MT(a.ramp_end) - MT(0)), 0, 1) + (a.dg / PALL if t >= MT(0) else 0.0)
    for g in PG:
        f[g] = 1.0 - rr - sum(a.e2scale * m / PG[g] for (r, m) in E2.get(g, []) if t >= MT(r))
    return f
base_iref = sm.iref
def iref(t):
    f = rfg(t); return base_iref(t) * np.array([f[g] for g in sm.rgrp])
sm.iref = iref
# rooftop PV (build_v2.py, S30 sec 22 / 28): per Spanish load bus, reference = bus V at t0 (held), latched trip fraction
# rising (T 0.05 s) across V_ref + dv0 .. dv1 kV; zone load factor 1 + PV_MW / P_load * fraction (lost PV = more net load)
import re as _re
PV = {}
blog = open(os.path.join(HERE, "..", "pscad", f"build_{os.path.basename(a.work.rstrip(chr(92) + '/'))}.out"), encoding="utf-8", errors="replace").read()
for m_ in _re.finditer(r"rooftop PV (\S+)\s*: load\s+([\d.]+) MW, trips\s+([\d.]+) MW", blog): PV[m_.group(1)] = (float(m_.group(2)), float(m_.group(3)))
bix = {b: i for i, b in enumerate(C["buses"])}
pvb = {b: [k for k, e in enumerate(sm.E) if e["bus"] == bix[b] and not e["name"].startswith("HVDC")] for b in PV if b in bix}
pvs = {b: 0.0 for b in pvb}; pvref = {}; base_lm = sm.lm.copy(); pvlog = []
print(f"rooftop PV: {'on' if a.pv == 'on' else 'off'}, {sum(v[1] for v in PV.values()):.0f} MW on {len(pvb)} buses, band +{a.pv_dv[0]:g}..+{a.pv_dv[1]:g} kV")
def hook(x, t):
    if a.pv != "on" or t < MT(0): return False
    V = np.abs(sm.Vcur) * 400.0
    if not pvref: pvref.update({b: V[bix[b]] for b in pvb})
    chg = False
    for b, ks in pvb.items():
        tgt = float(np.clip((V[bix[b]] - pvref[b] - a.pv_dv[0]) / (a.pv_dv[1] - a.pv_dv[0]), 0, 1))
        if tgt > pvs[b]:
            pvs[b] = min(tgt, pvs[b] + 0.01 / 0.05 * (tgt - pvs[b]) + 1e-12); chg = True
            for k in ks: sm.lm[k] = base_lm[k] * (1 + PV[b][1] / PV[b][0] * pvs[b])
    if chg: sm.refactor()
    pvlog.append((t, sum(PV[b][1] * pvs[b] for b in pvb)))
    return False
sm.stop = hook
o = sm.run(a.tend)
if pvlog: print(f"rooftop PV tripped at the end: {pvlog[-1][1]:.0f} MW")
tt = o["t"]; F = [rfg(x) for x in tt]
for g in ("N", "S", "O"): o[f"RF_{g}"] = np.array([f[g] for f in F])
out = a.out or os.path.join(HERE, f"out_rp_{os.path.basename(a.work)}.npz")
from rms_sim import VB
np.savez_compressed(out, buses=np.array(C["buses"]), units=np.array([u["name"] for u in C["units"]]), res=np.array([r["name"] for r in C["res"]]),
                    Vlf=np.array([C["Vlf"][b] * VB for b in C["buses"]]), **o)   # same layout as rms_sim.py
print("written", out)
