r"""Driving-point impedance of the RES TS nodes in the offline network (RUNLOG S34c sec 99, agent claude-main; work by a subagent).

usage: python iberia_eq/pscad/tsz_check.py <run> --at 76.3 [--var "name:key=val,..." ...]
The network as fullnet_swing / slip_centre_op build it at r --at (loads by the built law at the recorded V, every synchronous unit
as its EMF admittance behind xd 0.25 on its own base, RES as current sources = open), keys as fullnet (lx.<line>=scale, xew ...).
Prints |Z_kk| [ohm on 400 kV] at BAD-TS, WAN-TS, GRA-TS, BAD, WAN, SCE, CAC, GRA, PT-S: dV / dI for a current (Q) injection there,
i.e. dV/dQ in ohm. (The LF probe with PV units, cal_grats, holds the unit terminals: smaller; this one keeps the units' transient
reactance, the slip-time view.)
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
args = sys.argv[1:]; run = args[0]; at = float(args[args.index("--at") + 1]) if "--at" in args else 76.3
vars_ = [args[i + 1] for i, a in enumerate(args) if a == "--var"]
sys.argv = [sys.argv[0], run, "--at", str(at), "--xd", "0.25"]
import slip_centre_op as S
S.RESMAP_CALLS = True; S.resmap(); S.centre_phasors(at - 0.2, at + 0.2)
BUS = ["BAD-TS", "WAN-TS", "GRA-TS", "BAD", "WAN", "SCE", "CAC", "GRA", "PT-S"]
print(f"{run} r {at}: |Z_kk| [ohm, 400 kV]  " + " ".join(f"{b:>7s}" for b in BUS))
for v in ["base:"] + vars_:
    nm, kv = v.split(":", 1); var = dict(lf2=1.0, mz=1.0, **{k: float(x) for k, x in (p.split("=") for p in kv.split(",") if p)})
    B = S.build(var); net, BI, Ya, idx, *_ = S.state(var, B, S.k)
    Z = np.linalg.inv(Ya) * S.ZB
    print(f"  {nm:12s} " + " ".join(f"{abs(Z[idx(b), idx(b)]) if b in BI else float('nan'):7.1f}" for b in BUS))
