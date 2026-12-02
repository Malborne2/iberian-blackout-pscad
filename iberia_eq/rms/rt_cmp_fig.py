r"""Real-time PSCAD run (staged, joined) against a real-time twin replay: zone voltages, tie flow, Iberian frequency,
conventional-unit Q (S31 sec 77). usage: python rt_cmp_fig.py v11c --prefix v11b,v11a --twin rt2_0.0032 [--twin ...]
Report time r = t - 12. Prints the values at key report times; writes iberia_eq/pscad/figs/rt_cmp_<pscad tag>.png."""
import argparse, os, sys, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "pscad"))
from legacy_out import load
from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("tag"); ap.add_argument("--prefix", default=""); ap.add_argument("--twin", action="append", default=[]); a = ap.parse_args()
t, c = load(os.path.join(r"C:\PSCAD_work\v2_runs", a.tag), "v2")
for p in [x for x in a.prefix.split(",") if x]:
    tp, cp = load(os.path.join(r"C:\PSCAD_work\v2_runs", p), "v2"); m = tp < t[0]; c = {k: np.r_[cp[k][m], c[k]] for k in c if k in cp}; t = np.r_[tp[m], t]
r = t - 12; dec = slice(None, None, max(1, int(0.01 / np.median(np.diff(t)))))
BUS = ("BAD_TS", "SCE", "GRA", "WAN_TS", "CAC", "MAD")
PV = {b: np.interp(t, *(lambda q: (q["t"], q["V"]))(pmu(t, c[f"V_{b}[1]"], c[f"V_{b}[2]"], c[f"V_{b}[3]"], cycles=3))) for b in BUS}
ins = sorted({k.split(":")[0] for k in c if k.startswith("SyncUnit(")}); F = np.array([c[i + ":Wspd"] for i in ins]) / (2 * np.pi)
ib = np.abs(F[:, -1] - np.median(F[:, -1])) < 1.0; Fm = F[ib].mean(0)
P0 = {i: float(np.mean(c[i + ":POUT"][(r > -1) & (r < 0)])) for i in ins}
TW = []
for tg in a.twin:
    d = np.load(os.path.join(H, "sweep", f"cal_{tg}.npz"), allow_pickle=True); TW.append((tg, d, list(d["buses"]), list(d["units"])))
KT = (0, 20, 40, 57, 65, 70, 74, 76, 77, 78, 79)
print("bus        " + " ".join(f"{x:6.0f}" for x in KT))
for b in BUS:
    print(f"{b:7s} PS " + " ".join(f"{np.interp(x, r, PV[b]):6.1f}" for x in KT))
    for tg, d, bl, ul in TW:
        bb = b.replace("_", "-"); v = d["V"][:, bl.index(bb)] * (400 if d["V"].max() < 5 else 1)
        print(f"{'':7s} {tg[:3]} " + " ".join(f"{np.interp(x, d['t'] - 12, v):6.1f}" for x in KT))
print("PSCAD unit Q (Mvar) by P0 (MW at r -1..0):")
for i in sorted(ins, key=lambda i: -P0[i]):
    if abs(P0[i]) > 50: print(f"  P {P0[i]:7.0f} Q " + " ".join(f"{np.interp(x, r, c[i + ':QOUT']):6.0f}" for x in KT))
for tg, d, bl, ul in TW:
    print(f"twin {tg} unit Q:"); P = d["P"]; Q = d["Q"]; tt = d["t"] - 12; k0 = np.argmin(abs(tt + 0.5))
    for j, u in enumerate(ul):
        if abs(P[k0, j]) > 0.5 or abs(P[k0, j]) > 50: print(f"  {str(u)[:14]:14s} P {P[k0, j]:7.1f} Q " + " ".join(f"{np.interp(x, tt, Q[:, j]):6.1f}" for x in KT))
fig, ax = plt.subplots(4, 1, figsize=(12, 13), sharex=True)
for k, b in enumerate(("BAD_TS", "SCE", "GRA")):
    ax[0 if k < 2 else 1].plot(r[dec], PV[b][dec], f"C{k}", lw=1.3, label=f"PSCAD {a.tag} {b}")
    for tg, d, bl, ul in TW:
        v = d["V"][:, bl.index(b.replace("_", "-"))] * (400 if d["V"].max() < 5 else 1); ax[0 if k < 2 else 1].plot(d["t"] - 12, v, f"C{k}", ls="--", lw=1, label=f"twin {tg} {b}")
ax[0].axhline(438.2, color="C0", ls=":", lw=1); ax[0].text(1, 438.6, "4a relay (PSCAD v11)", fontsize=8)
if "PFR" in c: ax[2].plot(r[dec], -c["PFR"][dec], "k", lw=1.2, label="PSCAD AC import")
for tg, d, bl, ul in TW: ax[2].plot(d["t"] - 12, -d["Ptie"], "k--", lw=1, label=f"twin {tg}")
ax[3].plot(r[dec], Fm[dec], "k", lw=1.2, label="PSCAD Iberian mean f")
for tg, d, bl, ul in TW:
    w = d["w"]; ax[3].plot(d["t"] - 12, (w.mean(1) if w.ndim == 2 else w) * (50 if np.nanmax(w) < 5 else 1 / (2 * np.pi)), "k--", lw=1, label=f"twin {tg}")
for x, lb in zip(ax, ("kV", "kV", "MW import", "Hz")): x.set_ylabel(lb); x.grid(alpha=.3); x.legend(fontsize=7, loc="upper left"); x.axvline(76.46, color="grey", ls="--", lw=.8)
ax[0].set_ylim(405, 465); ax[1].set_ylim(405, 465); ax[3].set_ylim(47.5, 50.3); ax[3].set_xlim(-2, 84); ax[3].set_xlabel("report time r (s after 12:32:00)")
out = os.path.join(H, "..", "pscad", "figs", f"rt_cmp_{a.tag}.png"); fig.tight_layout(); fig.savefig(out, dpi=120); print("written", out)
