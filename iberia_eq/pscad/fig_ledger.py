"""Figure of the trip ledger (RUNLOG sec 112): MW and Mvar lost against the report, and the final fall with the offline fix.
usage: fig_ledger.py <run> <offline .npy as built> <offline .npy with fix> <out.png>      env PSCAD_RUNS, PSCAD_CASES"""
import csv, os, sys, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from legacy_out import load
import res_loss
run, f0, f1, out = sys.argv[1:5]; os.environ["PSCAD_RUNROOT"] = os.environ["PSCAD_CASES"]; bld = res_loss.build_of(run); H = os.path.dirname(os.path.abspath(__file__))
rd = lambda f, k: np.array([(float(x["t_sim_s"]), float(x[k])) for x in csv.DictReader(open(os.path.join(H, "../../data", f), encoding="utf-8")) if x[k] not in ("", "nan")]).T
t, c = load(os.path.join(os.environ["PSCAD_RUNS"], run), "v2"); r = np.asarray(t, float) - 12; n = int(round(.06 / np.median(np.diff(r)))); K = np.ones(n) / n; sm = lambda x: np.convolve(x, K, "same"); k0 = np.searchsorted(r, 76.3); ch = lambda k: np.asarray(c[k], float)
rel = np.zeros(len(r)); q = np.zeros(len(r))
for h, nm, S in res_loss.instances(bld):
    P = sm(ch(h + ":VD") * ch(h + ":ID") + ch(h + ":VQ") * ch(h + ":IQ")) * S; q += sm(ch(h + ":VQ") * ch(h + ":ID") - ch(h + ":VD") * ch(h + ":IQ")) * S; sh = ch(h + ":STGSH")
    rel += P[k0] * ((sh[k0] - sh) / sh[k0] if nm.startswith("A") else (ch(h + ":TRIP") > .5) * 1.)
v = np.sqrt(sm(sum(ch(f"V_CAR[{i}]") ** 2 for i in (1, 2, 3)))); w = (r > 76.3) & (r < 84.2)
R = np.arange(76.3, 81.6, .01); fig, ax = plt.subplots(1, 3, figsize=(15, 4), constrained_layout=True)
L = rd("targets_fig3-7b.csv", [k for k in next(csv.reader(open(os.path.join(H, "../../data/targets_fig3-7b.csv"), encoding="utf-8"))) if "loss" in k.lower() or "MW" in k][0])
ax[0].plot(*L, "k", label="Report, Fig 3-7b (starts at 930 MW)"); ax[0].plot(r[w], rel[w], "tab:red", label="Model, plants tripped by relays"); ax[0].set(title="Cumulative imbalance (report) and tripped plants (model), MW", xlim=(76.3, 84), ylim=(0, 18000))
rq = {77: 202, 78: 475, 79: 688, 79.5: 922, 80: 949, 80.5: 1211, 81: 1262, 81.5: 1327}; lo = [202, 469, 622, 780, 798, 975, 1010, 1053]; hi = [202, 485, 789, 1141, 1181, 1574, 1651, 1749]
ax[1].fill_between(list(rq), lo, hi, color="0.8", label="Report, estimated range"); ax[1].plot(list(rq), list(rq.values()), "k", label="Report, central"); ax[1].plot(r[w], (q[k0] - q)[w], "tab:red", label="Model"); ax[1].set(title="Reactive absorption lost (Mvar)", xlim=(76.3, 84), ylim=(0, 2300))
V = rd("targets_fig3-7b.csv", "Vmax_400kV"); ax[2].plot(*V, "k", label="Report, Fig 3-7b"); ax[2].plot(r[w], v[w], "tab:red", label=f"PSCAD ({run})")
for f, col, s in ((f0, "tab:orange", "Offline, as built"), (f1, "tab:blue", "Offline, nuclear times + 6 units disconnect")): o = np.load(f); ax[2].plot(o[:, 0], o[:, 3], col, ls="--", label=s)
ax[2].set(title="Voltage in the final fall (kV)", xlim=(81.5, 84), ylim=(380, 485))
for a in ax: a.set_xlabel("Time after 12:32:00 (s)"); a.grid(alpha=.3); a.legend(fontsize=7)
fig.savefig(out, dpi=140)
