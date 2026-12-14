r"""Cumulative generation loss of PSCAD runs vs the report (RUNLOG S34c sec 80, agent claude-main).

usage: python iberia_eq/pscad/fig_loss_budget.py <run>:<label> ... --out figs_s34/x.png
Report: Table 3-3 named + Table 3-1 unnamed (patch_v8 list) and Fig 3-7b cumulative imbalance (to r 83.7), since r 76.2.
Model: RES_Plant output lost since r 76.2 (res_budget.py via loss_budget_t31.py).
"""
import argparse, os, re, subprocess, sys
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
ap = argparse.ArgumentParser(); ap.add_argument("runs", nargs="+"); ap.add_argument("--out", required=True); A = ap.parse_args()
names = [s.split(":", 1)[0] for s in A.runs]; labs = [s.split(":", 1)[1] for s in A.runs]
out = subprocess.run([sys.executable, os.path.join(HERE, "loss_budget_t31.py"), *names], capture_output=True, text=True, cwd=ROOT).stdout
rows = [l for l in out.splitlines() if re.match(r"^\s*\d+\.\d+ \|", l)]
r = [float(l.split("|")[0]) for l in rows]
t31 = [float(l.split("|")[1].split()[2]) / 1000 for l in rows]
f3b = [float(l.split("|")[2].split()[1]) / 1000 for l in rows]
fig, ax = plt.subplots(figsize=(10, 5))
ax.plot(r, t31, "k", lw=2.4, marker="o", label="report: Table 3-3 + Table 3-1 list")
ax.plot(r, f3b, "k--", lw=1.8, label="report: Fig 3-7b imbalance")
for k, lab in enumerate(labs):
    ax.plot(r, [float(l.split("|")[3].split()[k]) / 1000 for l in rows], lw=1.5, marker="s", ms=3, label=lab)
ax.set_xlabel("r = s after 12:32:00"); ax.set_ylabel("GW lost since r 76.2"); ax.grid(alpha=.3); ax.legend(fontsize=8)
ax.set_title("Generation lost: the model's cascade is ~1.8 GW early at r 79-80, then close to Fig 3-7b")
plt.tight_layout(); plt.savefig(A.out, dpi=120); print("written", A.out)
