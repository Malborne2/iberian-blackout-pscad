r"""Granada TS link reactance for PSCAD (RUNLOG S34c sec 52, agent claude-main): at which X does a Granada TS bus, fed through
X from the GRA hub, reach the sourced trip level at the report time?

usage: python iberia_eq/pscad/gra_ts_x.py <B2 record, e.g. v33k1fxb> [--trip 417.9] [--r 57.14] [--x 4 6 8 11 14]
The Granada plant is found by behaviour: the RES_Plant whose TRIP flag rises at the forced trip (graf, r ~57.22). Its injection
S = P + jQ = ((VD ID + VQ IQ) + j(VQ ID - VD IQ)) x Sbase, Sbase 394.44 MVA (R1_Granada of the make_stagec kpf keys).
V_TS ~ V_hub + (R P + X Q) / V_hub (kV, MW, Mvar; R = 0.01 X), i.e. absorbing Q lowers the TS bus. First-order: the new bus
changes the network only by this link, and its I^2 X loss is ignored. [FR] 3.2.1.3.1: 242 kV on the 220 kV side = 417.9 kV at
400 kV at the trip; Table 3-3 event 3: 12:32:57.14 (r 57.14).
"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("rec"); ap.add_argument("--trip", type=float, default=417.9); ap.add_argument("--r", type=float, default=57.14)
ap.add_argument("--x", type=float, nargs="+", default=[4, 6, 8, 11, 14]); ap.add_argument("--sbase", type=float, default=394.44); A = ap.parse_args()
t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"), A.rec), "v2"); r = t - 12
pl = sorted({k.split(":")[0] for k in c if k.startswith("RES_Plant") and k.endswith(":ID")})
def cur(u): n = min(len(r), len(c[u + ":ID"])); return np.hypot(np.asarray(c[u + ":ID"])[:n], np.asarray(c[u + ":IQ"])[:n]), n
cand = []                                                                        # the plant whose TRIP flag rises within 0.3 s of the report time
for u in pl:
    if u + ":TRIP" not in c: continue
    v = np.asarray(c[u + ":TRIP"]); n = min(len(r), len(v)); ch = np.flatnonzero(np.diff(v[:n]) > 0.5)
    if len(ch) and abs(r[ch[0] + 1] - A.r) < 0.3: cand.append((u, float(r[ch[0] + 1])))
if len(cand) != 1: sys.exit(f"Granada plant not unique: {cand}")
u = cand[0][0]; n = min(len(r), *(len(c[u + q]) for q in (":VD", ":VQ", ":ID", ":IQ")))
VD, VQ, ID, IQ = (np.asarray(c[u + q])[:n] for q in (":VD", ":VQ", ":ID", ":IQ"))
P = (VD * ID + VQ * IQ) * A.sbase; Q = -(VQ * ID - VD * IQ) * A.sbase                 # injected Q (RES_Plant VQ ID - VD IQ > 0 = absorbing; checked vs the kpf keys)
ph = [np.asarray(c[f"V_GRA[{j}]"]) for j in (1, 2, 3)]; m = min(n, *map(len, ph)); q = pmu(t[:m], *(p[:m] for p in ph), cycles=3)
rv = q["t"] - 12; V = q["V"]
print(f"{A.rec}: Granada plant {u}; at r 56.5: P {np.interp(56.5, r[:n], P):.0f} MW, Q {np.interp(56.5, r[:n], Q):.0f} Mvar "
      f"(Q/P {np.interp(56.5, r[:n], Q)/np.interp(56.5, r[:n], P):.3f}), hub {np.interp(56.5, rv, V):.1f} kV")
win = (rv > 55.2) & (rv < A.r + 0.05)
for X in A.x:
    Pv = np.interp(rv, r[:n], P); Qv = np.interp(rv, r[:n], Q); vts = V + (0.01 * X * Pv + X * Qv) / V
    k = np.flatnonzero(win & (vts >= A.trip)); tx = rv[k[0]] if len(k) else np.nan
    print(f"  X {X:5.1f} ohm: V_TS at r 55.5 / 56.5 / 57.1 = {np.interp(55.5, rv, vts):.1f} / {np.interp(56.5, rv, vts):.1f} / "
          f"{np.interp(57.1, rv, vts):.1f} kV; first >= {A.trip} at r {tx:.2f} (window r 55.2-{A.r})")
