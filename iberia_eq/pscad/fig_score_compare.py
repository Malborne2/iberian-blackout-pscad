r"""Side-by-side report_overlay scores of runs, grouped by what they measure (RUNLOG S34c sec 83, agent claude-main).

usage: python iberia_eq/pscad/fig_score_compare.py <score file written by report_overlay.py --score> --out figs_s34/x.png
Terms (report_overlay.py): e18 / r18 mean / RMS Carmona error vs Fig 1-8 over r 0-78.8 (kV); ra / rb / rc RMS Carmona error in the
windows after r 76 vs Fig 3-7b (kV); f49.5 / f49 / f48 |crossing time error| (s); brk |France separation error| (s); sl1 |first
slip time - 80.52| (s); exr RMS France-exchange error vs Fig 4-91 (GW); lg79 / lg80 generation-lost excess vs Fig 3-7a (GW).
"""
import argparse
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
ap = argparse.ArgumentParser(); ap.add_argument("score"); ap.add_argument("--out", required=True); A = ap.parse_args()
rows = [l.split() for l in open(A.score) if l.strip()]
runs = [r[0] for r in rows]; S = [dict(kv.split("=") for kv in r[1:]) for r in rows]
G = [("pre-event voltage\n(Carmona r 0-78.8, kV)", [("e18", 1, "mean |err|"), ("r18", 1, "RMS")]),
     ("event voltage\n(Carmona r 76+, kV)", [("ra", 1, "win a"), ("rb", 1, "win b (dip)"), ("rc", 1, "win c")]),
     ("frequency / separation\n(s)", [("f49.5", 1, "f<49.5"), ("f49", 1, "f<49"), ("f48", 1, "f<48"), ("brk", 1, "France sep")]),
     ("France exchange\n(GW)", [("exr", 1e-3, "RMS")]),
     ("generation lost excess\n(GW)", [("lg79", 1e-3, "r 79"), ("lg80", 1e-3, "r 80")])]
fig, ax = plt.subplots(1, len(G), figsize=(17, 4.8))
for a, (title, terms) in zip(ax, G):
    x = np.arange(len(terms)); w = 0.8 / len(runs)
    for k, (run, s) in enumerate(zip(runs, S)):
        v = [abs(float(s.get(t, "nan"))) * sc for t, sc, _ in terms]
        a.bar(x + k * w, v, w, label=run)
    a.set_xticks(x + w * (len(runs) - 1) / 2); a.set_xticklabels([lab for _, _, lab in terms], fontsize=8); a.set_title(title, fontsize=9); a.grid(axis="y", alpha=.3)
ax[0].legend(fontsize=8); fig.suptitle("Error vs the report (lower is better)", fontsize=11)
plt.tight_layout(); plt.savefig(A.out, dpi=115); print("written", A.out)
