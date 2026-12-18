r"""Why the synchronous units stop absorbing after the France separation (RUNLOG S34 sec 188).

q_sag_balance (sec 187) showed the units G1-G8 release ~2.4 Gvar of absorption between r 81.75 and 82.0 while V rises. This script
splits each unit's exciter reference into its parts, as SyncUnit.f builds it (exc_chain.py docstring):
  VREFO (recorded) = VREF0 + DVR,  DVR = DVRI (Q-hold integral) + VSS (PSS, run here on the recorded speed) + UELS (UEL, from QOUT)
VREF0 is taken from r 76.05 (stage-C records start at r 76.0) assuming DVRI = 0 there; DVRI is the remainder. Also prints P, Q, V, speed and the exciter output EFD0ch.
usage: python iberia_eq\pscad\gen_absorb_trace.py <run> <build> [--at 81.5 81.75 82.0 82.25 82.5] [--fig out.png]
"""
import argparse, os
import numpy as np
from legacy_out import load
from exc_chain import unit_params, PSS, uels, W0
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("build")
ap.add_argument("--at", type=float, nargs="+", default=[81.5, 81.75, 82.0, 82.25, 82.5]); ap.add_argument("--fig"); A = ap.parse_args()
R = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"); W = os.environ.get("PSCAD_WORK", r"C:\PSCAD_work")
t, c = load(os.path.join(R, A.run), "v2"); r = t - 12
PP = unit_params(os.path.join(W, A.build))
def at(x, y): m = (r > y - 0.01) & (r < y + 0.01); return float(np.mean(x[m]))
rows = {}
for u, P in PP.items():
    if P["P0"] in (-795.0, 0.0) or P["Sbase"] >= 10000: continue            # CE equivalents / Morocco
    g = lambda k: np.asarray(c[f"{u}:{k}"], float)[:len(t)]
    w = g("Wspd") / W0; pss = PSS(P); pss.init(w[0]); vss = np.zeros(len(t)); dt = np.diff(t, prepend=t[0])
    for k in range(len(t)): vss[k] = pss.step(w[k], dt[k])
    q = g("QOUT"); ue = np.array([uels(P, x) for x in q]); vr = g("VREFO")
    vref0 = at(vr, 76.05) - at(vss, 76.05) - at(ue, 76.05); dvri = vr - vref0 - vss - ue
    rows[u] = dict(P=P, r=r, q=q * P["Sbase"], qpu=q, ue=ue, vss=vss, dvri=dvri, vr=vr, v=g("VIT[1]"), p=g("POUT") * P["Sbase"],
                   w=w, efd=g("EFD0ch"), vref0=vref0)
print(f"# {A.run}: per unit at r {A.at}; Q Mvar / UELS / VSS / DVRI / V pu / P MW / EFD")
for u, d in rows.items():
    P = d["P"]; print(f"{u:13s} P0 {P['P0']:6.0f} Sb {P['Sbase']:6.0f} Uelq {P['Uelq']:+.3f} Kuel {P['Kuel']:.2f} Kiq {P['Kiq']:.3f} "
                     f"Kdrp {P['Kdrp']:.3f} PSSK {P['PSSK']:.1f} VREF0 {d['vref0']:.3f}")
    for k, f in (("q", "{:8.0f}"), ("qpu", "{:8.3f}"), ("ue", "{:8.3f}"), ("vss", "{:8.3f}"), ("dvri", "{:8.3f}"), ("v", "{:8.3f}"),
                 ("p", "{:8.0f}"), ("efd", "{:8.3f}")):
        print(f"   {k:5s}" + "".join(f.format(at(d[k], x)) for x in A.at))
tot = {k: [sum(at(d[k], x) for d in rows.values()) for x in A.at] for k in ("q", "p")}
print("SUM Q Mvar " + " ".join(f"{x:8.0f}" for x in tot["q"]) + "   SUM P MW " + " ".join(f"{x:8.0f}" for x in tot["p"]))
if A.fig:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    big = sorted(rows, key=lambda u: at(rows[u]["q"], 81.75))[:8]
    fig, ax = plt.subplots(5, 1, figsize=(11, 13), sharex=True)
    for i, u in enumerate(big):
        d = rows[u]; lb = f"{u} P0 {d['P']['P0']:.0f}"
        for a, k in zip(ax, ("q", "ue", "vss", "dvri", "v")): a.plot(r, d[k], color=f"C{i}", lw=1, label=lb)
    for a, ttl in zip(ax, ("unit Q [Mvar] (- = absorbs)", "UEL output UELS [pu ref]", "PSS output VSS [pu ref]",
                           "Q-hold integral DVRI [pu ref] (remainder)", "terminal V [pu]")):
        a.set_title(ttl); a.grid(alpha=0.3)
    ax[0].legend(fontsize=7, ncol=4); ax[-1].set_xlim(81.0, 83.0); ax[-1].set_xlabel("report time r [s]")
    for a in ax: a.axvline(81.6, color="k", ls=":", lw=0.8)
    fig.suptitle(f"{A.run}: synchronous unit absorption and its exciter-reference parts"); fig.tight_layout(); fig.savefig(A.fig, dpi=110); print(A.fig)
