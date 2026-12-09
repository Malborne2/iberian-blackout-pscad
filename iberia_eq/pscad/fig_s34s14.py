r"""Figure for RUNLOG S34 sec 14 (agent claude-main): why v29ce and v30 stopped.
(a) GRA bus RMS on v29ceg (stopped by run_guard, Granada relay at r 51.30) and on c4t's chain (v26g0600b1 + v26g0608b), relay level 424.32 kV.
(b) stage A: P of E3 CAT (535 MW) in v30a (load split, old angles); its load-flow value is 535 MW.
usage: python iberia_eq/pscad/fig_s34s14.py  (PSCAD_RUNS / PSCAD_WORK = C:\PSCAD_work\claude-main)
"""
import os, subprocess, sys
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"); WK = os.environ.get("PSCAD_WORK", r"C:\PSCAD_work\claude-main")
def vgra(run, work):
    fo = os.path.join(RUNS, run); fo = fo if os.path.exists(os.path.join(fo, "v2.infx")) else os.path.join(WK, work, "v2.gf81_x86")
    t, c = load(fo, "v2"); ph = [np.asarray(c[f"V_GRA[{k}]"]) for k in (1, 2, 3)]; n = min(len(t), *map(len, ph))
    sq = sum(p[:n] ** 2 for p in ph) / 3.0; w = max(1, int(round(0.02 / (t[1] - t[0]))))
    return t[:n] - 12, np.sqrt(np.convolve(sq, np.ones(w) / w, mode="same")) * np.sqrt(3)
fig, ax = plt.subplots(1, 2, figsize=(13, 4.6))
r0a, v0a = vgra("v26g0600b1", "v26g0600"); r0b, v0b = vgra("v26g0608b", "v26g0608"); r1, v1 = vgra("v29cegb1", "v29ceg")
ax[0].plot(np.r_[r0a, r0b], np.r_[v0a, v0b], lw=0.8, label="c4t chain (Granada r 57.12)")
ax[0].plot(r1, v1, lw=0.8, label="v29ceg (calibrated CE; stopped r 51.3)")
ax[0].axhline(424.32, color="k", ls="--", lw=0.8, label="Granada relay 424.32 kV, Tt1 0.02 s")
ax[0].axvline(57.22, color="grey", ls=":", lw=0.8); ax[0].text(55.6, 406, "report r 57.22", fontsize=8)
ax[0].set_xlim(20, 60); ax[0].set_ylim(405, 430); ax[0].set_xlabel("r = t - 12 [s]"); ax[0].set_ylabel("GRA RMS LL [kV]")
ax[0].set_title("(a) Granada trips on the first peak over the level"); ax[0].legend(fontsize=8, loc="upper left")
t, c = load(os.path.join(RUNS, "v30a"), "v2"); k = next(k for k in c if k.endswith("SyncUnit(8):POUT"))   # E3 CAT (prerelease_dump.py, S34 sec 14)
n = min(len(t), len(c[k])); ax[1].plot(t[:n], np.asarray(c[k][:n]) * 594.4, lw=0.8, label="v30a stage A: E3 CAT (25 % CAT load on CAT-S, old angles)")
ax[1].axhline(535, color="k", ls="--", lw=0.8, label="P0 535 MW"); ax[1].set_xlim(0, 5); ax[1].set_ylim(-800, 1500); ax[1].set_xlabel("t [s] (stage A, release at 5 s)")
ax[1].set_ylabel("P [MW] (594.4 MVA base)"); ax[1].set_title("(b) E3 CAT motors when the load moves but the angles do not"); ax[1].legend(fontsize=8)
plt.tight_layout(); out = os.path.join(HERE, "figs_s34", "s34s14_failures.png"); os.makedirs(os.path.dirname(out), exist_ok=True); plt.savefig(out, dpi=130); print("written", out)
