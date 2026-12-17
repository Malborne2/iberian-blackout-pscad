r"""Figure of an os_screen round (RUNLOG S34 sec 154): dip and post-r 81 overshoot of chosen twin variants against the
best PSCAD run's record and the Final Report.
Panels: (1) Carmona-area 400 kV (twin WAN bus / PSCAD WAN; report Fig 3-7b '400 kV maximum' and Fig 1-10 Carmona);
(2) Madrid 400 kV (dip, overshoot); (3) Iberian frequency (twin vs report Fig 1-10).
usage: python iberia_eq\pscad\fig_os_screen.py <tag> <name>[,<name>..] [--out figs_s34/os_<tag>.png]
"""
import argparse, csv, os
import numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, "..", "..", "data")
ap = argparse.ArgumentParser(); ap.add_argument("tag"); ap.add_argument("names"); ap.add_argument("--out"); A = ap.parse_args()
def rd(n, col):
    rows = [r for r in csv.DictReader(open(os.path.join(DATA, f"targets_fig{n}.csv"), encoding="utf-8")) if r.get(col)]
    return np.array([float(r["t_sim_s"]) for r in rows]), np.array([float(r[col]) for r in rows])
lab = {}
for ln in open(os.path.join(HERE, "logs_s34", f"os_{A.tag}.txt"), encoding="utf-8"):
    p = ln.split()
    if p and not ln.startswith("#") and p[0] != "name": lab[p[0]] = (p[-1] if len(p) > 10 else "reference", p)
names = ["ref"] + [n for n in A.names.split(",") if n != "ref"]
D = {n: np.load(os.path.join(HERE, "dumps", f"os_{A.tag}_{A.tag}{n}.npz")) for n in names}
fig, ax = plt.subplots(3, 1, figsize=(11, 11), sharex=True); xl = (78.0, 84.0)
t7, v7 = rd("3-7b", "Vmax_400kV"); t1, v1 = rd("1-10", "V_carmona_kV"); tf1, f1 = rd("1-10", "f_iberia_Hz")
d0 = D["ref"]; t = d0["t"]
ax[0].plot(t7, v7, color="#c0392b", lw=2.2, label="Report Fig 3-7b (400 kV maximum, Carmona level)")
ax[0].plot(t1, v1, color="#e67e22", lw=1.4, label="Report Fig 1-10 Carmona")
ax[0].plot(t[:len(d0["rec_WAN"])], d0["rec_WAN"], color="k", lw=1.6, label="PSCAD best run v38gk3ec (WAN)")
ax[1].plot(t[:len(d0["rec_MAD"])], d0["rec_MAD"], color="k", lw=1.6, label="PSCAD best run v38gk3ec (MAD)")
cols = ["#7f8c8d", "#2471a3", "#239b56", "#8e44ad", "#d35400", "#16a085"]
for i, n in enumerate(names):
    d = D[n]; kv = "twin reference (as recorded cascade)" if n == "ref" else f"twin {n}: {lab.get(n, ('', ''))[0]}"
    st = dict(color=cols[i % len(cols)], lw=1.3, ls="--" if n == "ref" else "-")
    ax[0].plot(d["t"][:len(d["mod_WAN"])], d["mod_WAN"], label=kv, **st); ax[1].plot(d["t"][:len(d["mod_MAD"])], d["mod_MAD"], label=kv, **st)
    ax[2].plot(d["t"][:len(d["mod_fIb"])], d["mod_fIb"], label=kv, **st)
ax[2].plot(tf1, f1, color="#c0392b", lw=2.2, label="Report Fig 1-10 Iberian frequency")
for a_, yl, tt in ((ax[0], (400, 560), "South-west 400 kV: overshoot after r 81"), (ax[1], (340, 520), "Madrid 400 kV: dip (r 80-81) and overshoot"),
                   (ax[2], (47.0, 50.2), "Iberian frequency")):
    a_.set_xlim(*xl); a_.set_ylim(*yl); a_.grid(alpha=.3); a_.set_title(tt, fontsize=10); a_.legend(fontsize=7, loc="upper left")
ax[0].set_ylabel("kV"); ax[1].set_ylabel("kV"); ax[2].set_ylabel("Hz"); ax[2].set_xlabel("report time r [s after 12:32:00]")
fig.suptitle(f"Twin lever screen {A.tag} on the best run v38gk3ec (twin with DSO shedding + island-frequency shunts)", fontsize=11)
fig.tight_layout(); out = A.out or os.path.join(HERE, "figs_s34", f"os_{A.tag}.png"); fig.savefig(out, dpi=110); print(out)
