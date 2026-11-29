r"""Import ramp to loss of synchronism (S30 sec 36): the tie's dynamic import limit vs [CA] p.54/105 (4,609 MW AC at 90 deg).

usage: python iberia_eq\rms\rms_ramp.py C:\PSCAD_work\v4d [--ce key=value ...] [--rate 0.05] [--t0 12] [--tend 40] [--tag name]
From a cold settle, at t0 the RES driver factors of groups S and N fall linearly (rate per s, steps of 0.05 s, floor 0),
an Iberian generation loss growing at about rate x 15.6 GW/s, until Iberia slips. Slip = the Iberian mean unit frequency
leaves the reference (CE-West, or 50 Hz without the CE equivalent) by > 0.5 Hz, or unit spread > 1 Hz.
Prints the tie P at slip and its peak import before the slip, the RES loss then, and the time.
Figure figs/rms_ramp_<tag>.png.
"""
import argparse, os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from case_v2 import load_case
from rms_sim import Sim

ap = argparse.ArgumentParser(); ap.add_argument("work"); ap.add_argument("--ce", nargs="*"); ap.add_argument("--ceset", nargs="*", default=[])
ap.add_argument("--rate", type=float, default=0.05); ap.add_argument("--t0", type=float, default=12.0)
ap.add_argument("--tend", type=float, default=40.0); ap.add_argument("--tag", default="base"); ap.add_argument("--design", default="v4")
ap.add_argument("--uset", nargs="*", default=[]); a = ap.parse_args()
C = load_case(a.work)
from design import apply_design_case, apply_design
apply_design_case(C, a.design)
for nkv in a.uset:
    nm, k_, v_ = nkv.split("=")
    for u in C["units"]:
        if u["name"] == nm: u[k_] = float(v_)
if a.ce is not None:
    from ce_equiv import add_ce
    add_ce(C, **{kv.split("=")[0]: float(kv.split("=")[1]) for kv in a.ce})
    for kv in a.ceset:
        for u in C["units"]:
            if u["kind"] == "ce": u[kv.split("=")[0]] = float(kv.split("=")[1])
sm = Sim(C, 0.001); apply_design(sm, a.design)
ev = []
for k in range(int((a.tend - a.t0) / 0.05)):
    t = a.t0 + 0.05 * (k + 1); f = max(0.0, 1.0 - a.rate * (t - a.t0))
    ev += [(t, "resfac", "S", f), (t, "resfac", "N", f)]
sm.events = ev
iu = np.array([u["kind"] == "unit" for u in C["units"]]); iw_ = [i for i, u in enumerate(C["units"]) if u["name"] == "CE-West"]
sm.stop = lambda x, t: t > a.t0 and ((abs(x["w"][iu].mean() - (x["w"][iw_[0]] if iw_ else 1.0)) * 50 > 1.0) or np.ptp(x["w"][iu]) * 50 > 2.0)
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()): o = sm.run(a.tend)
t = o["t"]; U = C["units"]; ib = np.array([u["kind"] == "unit" for u in U])
fI = o["w"][:, ib].mean(1) * 50; sp = (o["w"][:, ib].max(1) - o["w"][:, ib].min(1)) * 50
fref = o["w"][:, [i for i, u in enumerate(U) if u["name"] == "CE-West"][0]] * 50 if a.ce is not None else np.full_like(fI, 50.0)
post = t >= a.t0; bad = post & ((np.abs(fI - fref) > 0.5) | (sp > 1.0))
ts = t[bad][0] if bad.any() else np.nan; pre = post & (t < (ts if bad.any() else np.inf))
pk = o["Ptie"][pre].min(); tpk = t[pre][np.argmin(o["Ptie"][pre])]
rl = o["Pres"][t <= a.t0].sum(1)[-1] - o["Pres"][np.searchsorted(t, tpk)].sum()
line = (f"{C['tag']} {a.tag}: ramp rate {a.rate}/s from {a.t0:g} s; peak import before slip {pk:+.0f} MW at {tpk - a.t0:.2f} s "
        f"(RES loss then {rl:.0f} MW); slip at {ts - a.t0:.2f} s" if bad.any() else f"{C['tag']} {a.tag}: no slip by {a.tend:g} s; min tie {pk:+.0f} MW")
print(line); open(os.path.join(HERE, "rms_ramp.txt"), "a", encoding="utf-8").write(line + "\n")
fig, ax = plt.subplots(2, 1, figsize=(10, 7), sharex=True)
ax[0].plot(t - a.t0, o["Ptie"]); ax[0].axhline(-4609, c="k", ls="--"); ax[0].text(0, -4500, "report: AC import 4,609 MW at the 90 deg slip", fontsize=8)
ax[0].set_ylabel("tie P (export > 0) [MW]"); ax[1].plot(t - a.t0, fI, label="Iberian mean f"); ax[1].plot(t - a.t0, fref, label="reference")
ax[1].set_ylabel("f [Hz]"); ax[1].set_xlabel("t - ramp start [s]"); ax[1].legend(); ax[1].set_ylim(48.5, 51.5)
for x_ in ax: x_.grid(alpha=.3)
ax[0].set_title(f"import ramp to slip: {C['tag']} {a.tag}"); fig.tight_layout()
fig.savefig(os.path.join(HERE, "..", "pscad", "figs", f"rms_ramp_{a.tag}.png"), dpi=110)
