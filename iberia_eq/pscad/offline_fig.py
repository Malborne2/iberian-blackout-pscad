r"""Offline (fullnet_swing dump) variants against the report after r 76 (RUNLOG S32 sec 23, agent claude-mac).

usage: python iberia_eq/pscad/offline_fig.py <run> <variant> [<variant> ...] [--dump offcar] [--k 0.9913] [--out png]
Panels (r 76-84): CAR proxy (K x model WAN) vs Fig 3-7b as printed and Fig 1-8 to r 78.8, with the model 400 kV maximum
(dotted) vs the [FR] p.123 network maxima; MAD frequency vs Fig 1-10; RES generation lost (fullnet mod_resP, plus a nli
ramp of the variant: embedded generation tripping counted as net load increase) vs Fig 3-7a (both from the Fig 3-7a value at
the window start). The first variant is drawn as the reference (grey), e.g. the plain replay of the record.
Variant levers are read from offline_car.py (--vars of the run that wrote the dumps must be passed again with --vars).
"""
import argparse, csv, os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "rms"))
from carmona_ref import fig37b, fig18
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("variants", nargs="+"); ap.add_argument("--dump", default=os.path.join(HERE, "offcar"))
ap.add_argument("--k", type=float, default=0.9913); ap.add_argument("--vars", default="", help="'name=key=v,...;...' levers (for the nli ramp and the legend)")
ap.add_argument("--out"); a = ap.parse_args()
LV = {}
for s_ in filter(None, a.vars.split(";")): n_, v_ = s_.split("=", 1); LV[n_] = v_
def rd(n):
    rows = list(csv.DictReader(open(os.path.join(HERE, "..", "..", "data", f"targets_fig{n}.csv"), encoding="utf-8")))
    return {k: np.array([float(r[k]) if r[k] not in ("", None) else np.nan for r in rows]) for k in rows[0] if k != "source"}
F7A, F110 = rd("3-7a"), rd("1-10"); t7, v7 = fig37b(); t18, v18 = fig18()
fig, ax = plt.subplots(3, 1, figsize=(11, 11), sharex=True)
ax[0].plot(t7, v7, color="#c0392b", lw=2.2, label="Report: Fig 3-7b as printed (Carmona level)")
m = t18 >= 74; ax[0].plot(t18[m], v18[m], color="#e67e22", lw=1.5, label="Report: Fig 1-8 Carmona (to r 78.8)")
ax[0].plot([77, 78], [442.5, 451.4], "*", ms=14, color="#555", label="Report p.123: network-wide 400 kV maximum")
ax[1].plot(F110["t_sim_s"], F110["f_iberia_Hz"], color="#c0392b", lw=2.2, label="Report: Iberian frequency (Fig 1-10)")
ax[2].plot(F7A["t_sim_s"], F7A["cum_imbalance_MW"], color="#c0392b", lw=2.2, label="Report: accumulated imbalance (Fig 3-7a)")
COL = ["#888888", "#117a65", "#1f4e9c", "#8e44ad"]
for j, nm in enumerate(a.variants):
    d = np.load(os.path.join(a.dump, f"{a.run}_{nm}.npz")); t = d["t"]; c = COL[j % len(COL)]; lab = f"{nm}" + (f" ({LV[nm]})" if nm in LV else "")
    lw = 1.0 if j == 0 else 1.6
    ax[0].plot(t, a.k * d["mod_WAN"], color=c, lw=lw, label=f"Model CAR proxy {a.k} x WAN: {lab}")
    V = np.vstack([d[k] for k in d.files if k.startswith("mod_") and k not in ("mod_resP", "mod_recResP")])
    ax[0].plot(t, np.nanmax(V, axis=0), ":", color=c, lw=0.9)
    ax[1].plot(d["f_t"], d["f_mad"], color=c, lw=lw, label=f"Model MAD bus: {nm}")
    if "mod_resP" in d.files:
        kv = dict(x.split("=") for x in LV.get(nm, "").split(",") if "=" in x)
        nl = float(kv.get("nli", 0)); n0, n1 = float(kv.get("nl0", 77)), float(kv.get("nl1", 79.6))
        base = np.interp(t[0], F7A["t_sim_s"], F7A["cum_imbalance_MW"])
        loss = base + d["mod_resP"][0] - d["mod_resP"] + nl * np.clip((t - n0) / (n1 - n0), 0, 1)
        ax[2].plot(t, loss, color=c, lw=lw, label=f"Model RES lost (+ net load increase): {nm}")
ax[0].set_ylim(400, 500); ax[0].set_ylabel("400 kV [kV]"); ax[1].set_ylim(47, 50.5); ax[1].set_ylabel("frequency [Hz]")
ax[2].set_ylim(0, 10000); ax[2].set_ylabel("MW"); ax[2].set_xlabel("report time [s after 12:32:00]")
for x in ax: x.grid(alpha=0.3); x.legend(fontsize=7, loc="upper left"); x.set_xlim(76, 84)
ax[0].set_title(f"Offline (fullnet_swing) on {a.run}: dotted = model 400 kV maximum over all buses")
fig.tight_layout(); out = a.out or os.path.join(HERE, "figs", f"offline_{a.run}_{a.variants[-1]}.png"); fig.savefig(out, dpi=110); print("wrote", out)
