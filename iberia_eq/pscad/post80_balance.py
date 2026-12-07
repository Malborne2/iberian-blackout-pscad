r"""Why PSCAD runs away after r 80 (RUNLOG S32 sec 21, agent claude-mac): the Iberian P / Q balance of a stage-C record, r 79-84.

usage: python iberia_eq/pscad/post80_balance.py <run> [--runs-root C:\PSCAD_work\claude-mac\v2_runs] [--step 0.25] [--t0 12]
Prints per time step (r = t - t0): WAN / CAT / MAD 400 kV (PMU, 3 cycles), mean machine frequency, sum of synchronous P / Q
(SyncUnit + PumpUnit, as recorded POUT / QOUT), RES plants in service and their P / Q (VD ID + VQ IQ, VQ ID - VD IQ in the
plants' own per unit x Sbase), France tie P / Q (PFR / QFR), load scale M_ES, LFDD factors RF_N / RF_S, and the breaker /
DRS states. Read-only on the record.
"""
import argparse, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--runs-root", default=r"C:\PSCAD_work\claude-mac\v2_runs")
ap.add_argument("--step", type=float, default=0.25); ap.add_argument("--t0", type=float, default=12.0); ap.add_argument("--r0", type=float, default=79.0)
ap.add_argument("--r1", type=float, default=84.0)
ap.add_argument("--summary", action="store_true", help="one line: WAN min r 79.5-81.5, WAN max r 81.5-83.5, first OOS / BRKFR / M_ES < 0.95 / f < 48 Hz times"); a = ap.parse_args()
t, c = load(os.path.join(a.runs_root, a.run), "v2")
at = lambda k, r: float(np.interp(a.t0 + r, t, c[k]))
V = {b: pmu(t, c[f"V_{b}[1]"], c[f"V_{b}[2]"], c[f"V_{b}[3]"], cycles=3) for b in ("WAN", "CAT", "MAD", "BAD") if f"V_{b}[1]" in c}
SU = sorted({k.split(":")[0] for k in c if k.startswith(("SyncUnit(", "PumpUnit("))})
RP = sorted({k.split(":")[0] for k in c if k.startswith("RES_Plant(")}, key=lambda s: int(re.findall(r"\d+", s)[0]))
if a.summary:
    w = V["WAN"]; r_ = w["t"] - a.t0; m1 = (r_ >= 79.5) & (r_ < 81.5); m2 = (r_ >= 81.5) & (r_ < 83.5)
    tr = t - a.t0; first = lambda m: f"{tr[m][0]:6.2f}" if m.any() else "    - "
    f_ = np.mean([c[f"{u}:Wspd"] for u in SU if f"{u}:Wspd" in c], axis=0) / (2 * np.pi)
    print(f"{a.run:24s} WANmin {w['V'][m1].min():5.0f} @ {r_[m1][np.argmin(w['V'][m1])]:5.2f}  WANmax {w['V'][m2].max():5.0f} @ {r_[m2][np.argmax(w['V'][m2])]:5.2f}"
          f"  OOS {first(c['OOS'] > 0.5) if 'OOS' in c else '  - '}  BRKFR {first(c['BRKFR'] > 0.5)}  LFDD {first(c['M_ES'] < 0.95)}  f48 {first(f_ < 48)}"); sys.exit(0)
print(f"{a.run}: {len(SU)} synchronous / pump units, {len(RP)} RES plants; t {t[0]:.2f}-{t[-1]:.2f}")
hdr = ("   r   | WAN   CAT   MAD   BAD kV | f Hz  | sync P   sync Q | RES on  RES P   RES Q | FR P   FR Q | M_ES  RF_N RF_S | BRKFR DRS OOS")
print(hdr)
for r in np.arange(a.r0, a.r1 + 1e-9, a.step):
    tt = a.t0 + r
    if tt < t[0] or tt > t[-1]: continue
    vv = " ".join(f"{np.interp(tt, V[b]['t'], V[b]['V']):5.0f}" if b in V else "  -  " for b in ("WAN", "CAT", "MAD", "BAD"))
    f = np.mean([at(f"{u}:Wspd", r) for u in SU if f"{u}:Wspd" in c]) / (2 * np.pi) if SU else np.nan
    sp = sum(at(f"{u}:POUT", r) for u in SU if f"{u}:POUT" in c); sq = sum(at(f"{u}:QOUT", r) for u in SU if f"{u}:QOUT" in c)
    on = [p for p in RP if at(f"{p}:TRIP", r) < 0.5]
    rp = sum(at(f"{p}:VD", r) * at(f"{p}:ID", r) + at(f"{p}:VQ", r) * at(f"{p}:IQ", r) for p in on)
    rq = sum(at(f"{p}:VQ", r) * at(f"{p}:ID", r) - at(f"{p}:VD", r) * at(f"{p}:IQ", r) for p in on)
    g = lambda k: at(k, r) if k in c else np.nan
    print(f"{r:6.2f} | {vv} | {f:5.2f} | {sp:7.0f} {sq:7.0f} | {len(on):3d} {rp:8.2f} {rq:7.2f} | {g('PFR'):6.0f} {g('QFR'):6.0f} | "
          f"{g('M_ES'):5.3f} {g('RF_N'):4.2f} {g('RF_S'):4.2f} | {g('BRKFR'):4.0f} {g('DRS'):4.0f} {g('OOS'):4.0f}")
