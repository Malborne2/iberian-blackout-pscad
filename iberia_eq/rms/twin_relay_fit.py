r"""Approach B in the twin (RUNLOG S34 sec 24, agent claude-main): named-relay thresholds that make each relay trip at its PSCAD (c4t)
time on the twin's own path.

usage: python iberia_eq/rms/twin_relay_fit.py <twin forced .npz> --times R2_Badajoz4a=76.42,... --delays R2_Badajoz4a=0.42,... [--trel 0.15]
The forced twin run (rms_replay --report-times --rtimes <PSCAD times> with the relays parked) follows the same trip sequence as PSCAD.
For each relay: VMF = lag(bus V, trel); threshold = VMF at (t_trip - delay) - 0.05 kV, raised above the highest level VMF held for
`delay` before that (so it cannot trip earlier on that path). Prints the --rly-abs list for tw_c4t.sh.
Relay buses as the twin: R3 -> BAD-TS2, R7 -> BAD-TS3, R5 -> CYL, R11 -> VAL, others the plant bus (case_v2 RES lines, --split).
"""
import argparse
import numpy as np
BUS = {"R2_Badajoz4a": "BAD-TS", "R3_Badajoz4b": "BAD-TS2", "R4_Badajoz5b1": "BAD-TS", "R7_BadajozTS3": "BAD-TS3", "R6_Sevilla": "WAN-TS",
       "R9_Cadiz": "WAN-TS", "R8_Caceres": "CAC", "R5_Segovia": "CYL", "R10_Malaga": "GRA", "R11_Cuenca": "VAL", "R1_Granada": "GRA"}
ap = argparse.ArgumentParser(); ap.add_argument("npz"); ap.add_argument("--times", required=True); ap.add_argument("--delays", required=True)
ap.add_argument("--trel", type=float, default=0.15); A = ap.parse_args()
d = np.load(A.npz, allow_pickle=True); bl = list(d["buses"]); r = d["t"] - 12.0; dt = r[1] - r[0]
T = {k: float(v) for k, v in (x.split("=") for x in A.times.split(","))}; D = {k: float(v) for k, v in (x.split("=") for x in A.delays.split(","))}
out = []
for nm, tr in T.items():
    v = d["V"][:, bl.index(BUS[nm])]; vmf = np.empty_like(v); vmf[0] = v[0]
    for k in range(1, len(v)): vmf[k] = vmf[k - 1] + dt / A.trel * (v[k] - vmf[k - 1])
    k0 = int(np.searchsorted(r, tr - D[nm])); thr = vmf[k0] - 0.05
    n = max(1, int(round(D[nm] / dt))); held = max((vmf[k:k + n].min() for k in range(int(np.searchsorted(r, 60.0)), max(int(np.searchsorted(r, 60.0)) + 1, k0 - n))), default=-1)
    thr = max(thr, held + 0.05); out.append(f"{nm}={thr:.2f}")
    print(f"{nm:14s} at {BUS[nm]:8s}: trip {tr:6.2f} - {D[nm]:.2f} s -> VMF {vmf[k0]:.2f} kV, held before {held:.2f} -> threshold {thr:.2f} kV")
print("--rly-abs " + " ".join(out))
