r"""Figure: twin cascade replays (twin_cascade_cal.py, sweep\cal_<tag>.npz) against the PSCAD runs of the same settings (S31 sec 50).

usage: python iberia_eq\rms\twin_vs_pscad_cascade_fig.py rp6k rp6k_d1 rp6k_d2 [--t0 12 --tw 5] [--prefix rp6k]
Panels (report time): 400 kV maximum over the Spanish buses, the AC tie flow, the mean Iberian frequency; report lines
from data/targets_fig3-7a.csv and fig1-10. PSCAD runs restarted from the rp6k snapshot take rp6k before 23.0 s.
Writes iberia_eq/pscad/figs/twin_vs_pscad_cascade.png.
"""
import argparse, csv, os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); PS = os.path.join(HERE, "..", "pscad"); sys.path.insert(0, PS)
from legacy_out import load
from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("tags", nargs="+"); ap.add_argument("--t0", type=float, default=12.0); ap.add_argument("--tw", type=float, default=5.0)
ap.add_argument("--prefix", default="rp6k")
def RT(m): m = np.asarray(m, float); return np.where(m < a.t0 + 76 / a.tw, (m - a.t0) * a.tw, 76 + (m - a.t0 - 76 / a.tw))
SP = ("GRA", "BAD", "BAD_TS", "WAN", "WAN_TS", "SCE", "MAD", "CAT", "CAC", "SE", "VAL")
def rd(n):
    rows = list(csv.DictReader(open(os.path.join(HERE, "..", "..", "data", f"targets_fig{n}.csv"), encoding="utf-8")))
    return {k: np.array([float(r[k]) if r[k] else np.nan for r in rows]) for k in rows[0] if k != "source"}
F37, F110 = rd("3-7a"), rd("1-10")
ap.add_argument("--out", default="twin_vs_pscad_cascade"); a = ap.parse_args()
fig, ax = plt.subplots(4, 1, figsize=(12, 14), sharex=True)
ax[3].plot(F37["t_sim_s"], F37["cum_imbalance_MW"], color="#c0392b", lw=2.4, label="Report accumulated imbalance (Fig 3-7a)")
ax[0].plot(F37["t_sim_s"], F37["Vmax_400kV"], color="#c0392b", lw=2.4, label="Report 400 kV max (Fig 3-7a)")
ax[0].plot([77.0, 78.0], [442.5, 451.4], "*", color="#c0392b", ms=12, label="[FR] p.123 system maximum (12:33:17 / :18)")
ax[2].plot(F110["t_sim_s"], F110["f_iberia_Hz"], color="#c0392b", lw=2.4, label="Report Iberia (Fig 1-10)")
ax[1].plot([79.62], [-4609], "v", color="#c0392b", ms=10, label="[CA] import peak")
cols = plt.cm.tab10(np.arange(len(a.tags)))
pre = None
for tag, col in zip(a.tags, cols):
    d = np.load(os.path.join(HERE, "sweep", f"cal_{tag}.npz"), allow_pickle=True); bl = list(d["buses"]); r = RT(d["t"])
    ix = [bl.index(b.replace("_", "-")) for b in SP if b.replace("_", "-") in bl]; ok = np.all(np.abs(d["V"]) < 800, axis=1) & (d["w"].max(1) < 1.1)
    ok = np.cumprod(ok).astype(bool); r = np.where(ok, r, np.nan); vm = d["V"][:, ix].max(1)            # stop at the numerical collapse
    ax[0].plot(r, vm, color=col, lw=1.2, ls="--", label=f"twin {tag}")
    k0 = np.nanargmin(np.abs(r - 0.0)); ax[3].plot(r, d["Pres"][k0].sum() - d["Pres"].sum(1), color=col, lw=1.2, ls="--", label=f"twin {tag}")
    ax[1].plot(r, d["Ptie"], color=col, lw=1.2, ls="--", label=f"twin {tag}")
    ul = list(d["units"]); ib = [i for i, u in enumerate(ul) if not str(u).startswith(("CE", "Morocco"))]
    ax[2].plot(r, d["w"][:, ib].mean(1) * 50, color=col, lw=1.2, ls="--", label=f"twin {tag}")
    if not os.path.isdir(os.path.join(r"C:\PSCAD_work\v2_runs", tag)): continue
    t, c = load(os.path.join(r"C:\PSCAD_work\v2_runs", tag), "v2")
    if t[0] > 1 and a.prefix:
        if pre is None: pre = load(os.path.join(r"C:\PSCAD_work\v2_runs", a.prefix), "v2")
        m = pre[0] < t[0]; c = {k: np.r_[pre[1][k][m], c[k]] for k in c if k in pre[1]}; t = np.r_[pre[0][m], t]
    rp = RT(t); V = []
    for b in SP:
        if f"V_{b}[1]" in c:
            q = pmu(t, c[f"V_{b}[1]"], c[f"V_{b}[2]"], c[f"V_{b}[3]"], cycles=3); V.append(np.interp(t, q["t"], q["V"]))
    ax[0].plot(rp, np.max(V, 0), color=col, lw=1.4, label=f"PSCAD {tag}")
    w = max(1, int(round(0.2 / np.median(np.diff(t))))); ax[1].plot(rp, np.convolve(c["PFR"], np.ones(w) / w, "same"), color=col, lw=1.4, label=f"PSCAD {tag}")
    ins = sorted({k.split(":")[0] for k in c if k.startswith("SyncUnit(")}); F = np.array([c[i + ":Wspd"] for i in ins]) / (2 * np.pi)
    F = F[np.abs(F[:, -1] - np.median(F[:, -1])) < 1.0]; ax[2].plot(rp, F.mean(0), color=col, lw=1.4, label=f"PSCAD {tag}")
for x, yl, lim in zip(ax, ("400 kV max [kV]", "AC tie to France [MW]", "Iberian frequency [Hz]", "RES lost since 12:32:00 [MW]"), ((410, 500), (-5200, 1500), (47.5, 50.3), (0, 7000))):
    x.set_ylabel(yl); x.set_ylim(*lim); x.grid(alpha=0.3); x.legend(fontsize=7, ncol=3, loc="lower left"); x.set_xlim(55, 86)
    for tt in (57.22, 76.46, 79.62, 81.5): x.axvline(tt, color="#999", lw=0.6, ls=":")
ax[3].set_xlabel("report time [s after 12:32:00]"); ax[0].set_title("Twin (dashed) against PSCAD (solid), same settings")
out = os.path.join(PS, "figs", a.out + ".png"); fig.tight_layout(); fig.savefig(out, dpi=100); print(out)
