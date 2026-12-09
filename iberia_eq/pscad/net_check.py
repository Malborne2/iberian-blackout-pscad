r"""Static network check at one recorded instant, every bus and every machine (RUNLOG S34 sec 4, agent claude-main).

usage: python iberia_eq\pscad\net_check.py <run> --work <build> [--at 79.6] [--xd 0.25] [--var "k=v,.."]
slip_centre_op.state (lf2, mz) with the recorded EMFs: solves V = Ya^-1 (injections) and prints, per bus, model / recorded |V| [kV]
and angle vs MAD [deg]; per machine, the electrical P the solved network draws from its EMF vs the recorded POUT [MW]. A machine
whose static P differs from the record has a wrong network around it (load law, transformer, tie), which the replay's pmfix then
hides as a constant mechanical-power offset.
"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--work", required=True); ap.add_argument("--at", type=float, default=79.6)
ap.add_argument("--xd", type=float, default=0.25); ap.add_argument("--var", default=""); A = ap.parse_args()
sys.argv = ["slip_centre_op.py", A.run, "--work", A.work, "--at", str(A.at), "--xd", str(A.xd), "--lf2"]
import importlib; S = importlib.import_module("slip_centre_op")
S.RESMAP_CALLS = True; S.resmap(); S.centre_phasors(A.at - 0.2, A.at + 0.2)
var = {"lf2": 1.0, "mz": 1.0, **({k: float(v) for k, v in (x.split("=") for x in A.var.split(","))} if A.var else {})}
net, BI, Ya, idx, ice, iib, ires, Vm, src, nres, rsrc = S.state(var)
V = np.linalg.solve(Ya, ice + iib + ires); VB, SB = S.VB, S.SB; am, ar = np.angle(V[idx("MAD")]), np.angle(Vm["MAD"])
print(f"{A.run} r {A.at}: bus |V| model / record [kV], angle vs MAD model / record [deg]")
for b in sorted(BI):
    if b not in Vm: continue
    print(f"  {b:14s} {abs(V[idx(b)]) * VB:6.1f} / {abs(Vm[b]) * VB:6.1f}   {np.degrees(np.angle(V[idx(b)]) - am):+7.1f} / {np.degrees(np.angle(Vm[b]) - ar):+7.1f}")
print("machine: static P from the solved network vs recorded POUT [MW]")
for (b, E, y), i in zip(src, S.state.ids):
    Pe = (E * np.conj(y * (E - V[idx(b)]))).real * SB
    sb = next(sb_ for i_, d_, p0_, sb_, b_ in S.units if i_ == i)
    print(f"  {i:14s} {b:24s} {Pe:8.0f} / {S.ch(i + ':POUT', S.k) * sb:8.0f}   diff {Pe - S.ch(i + ':POUT', S.k) * sb:+7.0f}")
