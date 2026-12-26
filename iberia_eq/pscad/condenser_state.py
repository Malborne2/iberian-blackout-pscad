r"""Part II P4 (S36 sec 83; paper session 2026-12-26): start state of each new SyncUnit = its bus's voltage and angle in the control's cold stage
just before the release from source mode (Tstart 0.5 s), in the phase reference of the existing units. A source at the open-circuit bus voltage
carries no current, so the new unit is released with P = Q = 0 and the sample-and-hold of its torque (PMH, SyncUnit.f) captures 0; the other units
capture the same power as in the control.
Fit va = M sin(wt + phi) over t 1.80-1.98 s (source mode ends at S2M, t 2.0; earlier is the start-up inrush) on the record's phase-a channel V_<bus>[1]. Calibration bus: CAT_S, where G2 / G3 (P0 1045 / 1692) sit
directly on the bus, so in source mode it carries exactly their V0 / Ph0 (0.99592 / 0.094492); the fitted phase there gives the offset of the
record's sampling. V0 = M / (400 kV sqrt(2/3)).
usage: python iberia_eq\pscad\condenser_state.py --rec v76a --out condenser_state_v76a.json [--buses SCE,BAD,SE,VAL,GRA,CAC,MAD,CAT]
"""
import argparse, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from legacy_out import load
ap = argparse.ArgumentParser(); ap.add_argument("--rec", required=True); ap.add_argument("--out", required=True); ap.add_argument("--buses", default="SCE,BAD,SE,VAL,GRA,CAC,MAD,CAT")
ap.add_argument("--t0", type=float, default=1.80); ap.add_argument("--t1", type=float, default=1.98); a = ap.parse_args()   # S36 sec 88: just before S2M (t 2.0); t 0.3-0.5 is the start-up inrush
t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"), a.rec), "v2"); m = (t >= a.t0) & (t < a.t1); w = 2 * np.pi * 50
PK = 400.0 * np.sqrt(2.0 / 3.0)
def fit(b):
    s, co = np.linalg.lstsq(np.c_[np.sin(w * t[m]), np.cos(w * t[m])], c[f"V_{b}[1]"][m], rcond=None)[0]; return float(np.hypot(s, co)), float(np.arctan2(co, s))
Mc, pc = fit("CAT_S"); off = 0.094492 - pc
if abs(Mc / PK - 0.99592) > 5e-4: sys.exit(f"calibration bus CAT_S: V {Mc / PK:.5f} pu, expected 0.99592 (G2 / G3 V0): not in source mode or wrong record")
out = {"_note": f"{a.rec} t {a.t0}-{a.t1} s, phase offset {off:+.6f} rad from CAT_S"}
for b in a.buses.split(","):
    M, p = fit(b); out[b] = {"vm": round(M / PK, 6), "ph": round(p + off, 6)}; print(f"{b:4s} V0 {M / PK:.5f} Ph0 {p + off:+.6f} rad ({np.degrees(p + off):+.2f} deg)")
print(f"offset {off:+.6f} rad (CAT_S V {Mc / PK:.5f})"); json.dump(out, open(os.path.join(HERE, a.out), "w"), indent=1)
