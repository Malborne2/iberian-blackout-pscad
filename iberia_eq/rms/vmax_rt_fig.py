r"""Real-time twin: 400 kV maximum, SCE and BAD voltages against Fig 3-7a for the load-beta study (S31 sec 76).
usage: python vmax_rt_fig.py rt2_0.0032 rt2_b7 rt2_b8 rt2_b8s10   -> iberia_eq/pscad/figs/vmax_rt_beta.png"""
import csv, os, re, sys, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
H = os.path.dirname(os.path.abspath(__file__))
F = list(csv.DictReader(open(os.path.join(H, "..", "..", "data", "targets_fig3-7a.csv"))))
tr = np.array([float(x["t_sim_s"]) for x in F]); vr = np.array([float(x["Vmax_400kV"]) for x in F])
fig, ax = plt.subplots(1, 2, figsize=(13, 4.8), sharey=True)
for a, (x0, x1) in zip(ax, ((0, 82), (70, 82))):
    a.plot(tr, vr, "k", lw=2, label="Fig 3-7a (digitised)"); a.axhline(435, color="k", ls=":", lw=1); a.axvline(76.46, color="grey", ls="--", lw=1)
    a.plot([77, 78], [442.5, 451.4], "k*", ms=10, label="[FR] p.123 text")
for i, tg in enumerate(sys.argv[1:]):
    d = np.load(os.path.join(H, "sweep", f"cal_{tg}.npz"), allow_pickle=True); t = d["t"]; r = t - 12; b = list(d["buses"])
    sp = [b.index(x) for x in ("GRA", "BAD", "BAD-TS", "WAN", "WAN-TS", "SCE", "MAD", "CAT", "CAC", "SE", "VAL")]
    vm = d["V"][:, sp].max(1); vm = vm * (400 if vm.max() < 5 else 1)
    m = re.search(r"r +([0-9.]+) s\): relay R2", open(os.path.join(H, "sweep", f"cal_{tg}.log"), encoding="utf-8", errors="replace").read())
    lab = f"{tg} (4a {m.group(1) if m else '-'})"; c = f"C{i}"
    for a in ax: a.plot(r, vm, c, lw=1.2, label=lab)
    ax[1].plot(r, d["V"][:, b.index("BAD")] * (400 if d["V"].max() < 5 else 1), c, ls="--", lw=0.8)
for a, (x0, x1) in zip(ax, ((0, 82), (70, 82))): a.set_xlim(x0, x1); a.set_ylim(405, 460); a.set_xlabel("report time r (s after 12:32:00)"); a.grid(alpha=.3)
ax[0].set_ylabel("kV"); ax[0].set_title("400 kV maximum (solid); real-time twin"); ax[1].set_title("zoom; dashed = BAD bus"); ax[0].legend(fontsize=8)
out = os.path.join(H, "..", "pscad", "figs", "vmax_rt_beta.png"); fig.tight_layout(); fig.savefig(out, dpi=130); print("written", out)
