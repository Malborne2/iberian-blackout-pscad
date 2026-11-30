r"""Relay offsets consistent with the report's trip times (S31 sec 51).

usage: python iberia_eq\rms\fit_relay_dv.py <twin tag with --report-times> [--margin 0.3]
In a twin replay whose named plants were tripped at their Table 3-1 times (rms_replay.py --report-times), each relay's
own bus voltage (50 ms filtered, as the relay sees it) is read over the 0.1 s before its report trip time. The offset
dV = min(that window) - own pre-event bus V (mean over t0 - 1.5 .. t0) - margin is the threshold above pre-event that
makes the relay trip at the report time in the model's own voltage. Prints `--rly-dv name=dV` arguments and the
make_replay offsets (report V at trip - report pre-event V) for comparison. [fit] values.
"""
import argparse, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument("tag"); ap.add_argument("--margin", type=float, default=0.3); ap.add_argument("--t0", type=float, default=12.0)
ap.add_argument("--tw", type=float, default=5.0); a = ap.parse_args()
def MT(r): return a.t0 + r / a.tw if r < 76 else a.t0 + 76 / a.tw + (r - 76)
RT = {"R2_Badajoz4a": 76.443, "R3_Badajoz4b": 76.82, "R5_Segovia": 77.368, "R4_Badajoz5b1": 77.52, "R6_Sevilla": 77.78, "R7_BadajozTS3": 78.36,
      "R8_Caceres": 78.41, "R9_Cadiz": 78.68, "R10_Malaga": 78.846, "R11_Cuenca": 78.951}
BUS = {"R2_Badajoz4a": "BAD-TS", "R3_Badajoz4b": "BAD-TS", "R4_Badajoz5b1": "BAD-TS", "R7_BadajozTS3": "BAD-TS", "R6_Sevilla": "WAN-TS",
       "R9_Cadiz": "WAN-TS", "R8_Caceres": "CAC", "R5_Segovia": "CYL", "R10_Malaga": "GRA", "R11_Cuenca": "VAL"}
MR = {"R2_Badajoz4a": 435.0 - 412.5, "R3_Badajoz4b": 438.7 - 412.5, "R4_Badajoz5b1": 443.0 - 412.5, "R7_BadajozTS3": 447.7 - 412.5,
      "R6_Sevilla": 437.7 - 413.5, "R9_Cadiz": 248.2 / 220 * 400 - 414.0, "R8_Caceres": 444.3 - 406.0, "R5_Segovia": 436.5 - 405.0,
      "R10_Malaga": 448.6 - 415.0, "R11_Cuenca": 448.6 - 413.0}
d = np.load(os.path.join(HERE, "sweep", f"cal_{a.tag}.npz"), allow_pickle=True); t = d["t"]; bl = list(d["buses"]); dt = t[1] - t[0]
out = []
for nm, rr in RT.items():
    v = d["V"][:, bl.index(BUS[nm])]; vf = np.copy(v)
    for k in range(1, len(v)): vf[k] = vf[k - 1] + dt / 0.05 * (v[k] - vf[k - 1])
    pre = v[(t >= a.t0 - 1.5) & (t < a.t0)].mean(); w = (t >= MT(rr) - 0.1) & (t < MT(rr) - 0.005)
    dv = vf[w].min() - pre - a.margin; out.append(f"{nm}={dv:.1f}")
    print(f"  {nm:15s} bus {BUS[nm]:6s} pre {pre:6.1f}  V before report trip {vf[w].min():6.1f}  dV fit {dv:5.1f}  (make_replay {MR[nm]:5.1f})")
print("--rly-dv " + " ".join(out))
