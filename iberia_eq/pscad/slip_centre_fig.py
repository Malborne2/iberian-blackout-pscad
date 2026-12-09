r"""Where the slip centre sits and how it moves: recorded voltage profile along the Iberia - France path (RUNLOG S34 sec 3, claude-main).

usage: python iberia_eq\pscad\slip_centre_fig.py <run> [--at 79.6 80.2 80.5 80.7 80.85 81.0] [--out figs/slip_centre_<run>.png]
Path MAD - ARA - CAT-S - CAT - FR - CEW, x = accumulated series reactance [ohm] from MAD (pandapower lines of cal_s29 base_vk3_net.p
as split by slip_centre_op: ARA-CAT-S 28.2, CAT-S-CAT 8.6, CAT-FR 30.4; FR-CEW 16 ohm (L_CEW)); MAD-ARA from the net (equivalent
of the parallel paths). Bus voltage = 2-cycle PMU magnitude of the record; CEW (not recorded) = V_FR - j X_FR-CEW I_FR from PFR /
QFR. The slip centre is the point of minimum voltage when the angle across the path passes 180 deg; a profile whose minimum sits at
FR / on the tie is a border centre, one whose minimum sits at CAT is a centre inside Catalonia.
"""
import argparse, os, sys
import numpy as np
import pandapower as pp
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--at", nargs="+", type=float, default=[79.6, 80.2, 80.5, 80.7, 80.85, 81.0])
ap.add_argument("--out"); A = ap.parse_args(); out = A.out or os.path.join(HERE, "figs", f"slip_centre_{A.run}.png")
net = pp.from_pickle(os.path.join(os.path.dirname(HERE), "cal_s29", "base_vk3_net.p"))
def xline(a, b):
    xs = [ln.x_ohm_per_km * ln.length_km / ln.parallel for _, ln in net.line.iterrows() if {net.bus.name[ln.from_bus], net.bus.name[ln.to_bus]} == {a, b}]
    return 1.0 / sum(1.0 / x for x in xs) if xs else np.nan
x_mad_ara = xline("MAD", "ARA")
if not np.isfinite(x_mad_ara): x_mad_ara = 20.0                  # no direct line: nominal spacing for the plot only
X = [("MAD", 0.0), ("ARA", x_mad_ara), ("CAT_S", 28.2), ("CAT", 8.6), ("FR", 30.4), ("CEW", 16.0)]
xs = np.cumsum([x for _, x in X])
t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), A.run), "v2"); r = t - 12.0
Q = {b: pmu(t, c[f"V_{b}[1]"], c[f"V_{b}[2]"], c[f"V_{b}[3]"], cycles=2) for b, _ in X if f"V_{b}[1]" in c}
n = 20; sm = lambda x: np.convolve(np.pad(x, (n // 2, n - n // 2 - 1), mode="edge"), np.ones(n) / n, mode="valid")
pf, qf = sm(c["PFR"]), sm(c["QFR"])
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(9.5, 5))
for x0 in A.at:
    vv = []
    for b, _ in X:
        if b == "CEW":
            q = Q["FR"]; k = int(np.searchsorted(q["t"] - 12, x0)); vfr = q["V"][k] / 400 * np.exp(1j * q["ang"][k])
            kk = int(np.searchsorted(r, x0)); s = (pf[kk] + 1j * qf[kk]) / 100.0       # MW -> pu on 100 MVA
            i = np.conj(s / vfr); vv.append(abs(vfr - 1j * 16.0 / 1600.0 * i))      # ZB = 400^2 / 100 = 1600 ohm
        else:
            q = Q[b]; k = int(np.searchsorted(q["t"] - 12, x0)); vv.append(q["V"][k] / 400)
    j = int(np.argmin(vv)); ax.plot(xs, vv, "o-", lw=1.3, label=f"r {x0:.2f}: minimum at {X[j][0]} ({vv[j]:.2f} pu)")
for (b, _), x in zip(X, xs): ax.axvline(x, color="0.85", lw=0.8); ax.text(x, 1.17, b.replace("_", "-"), ha="center", fontsize=9)
ax.set_xlabel("accumulated series reactance from MAD [ohm]"); ax.set_ylabel("PMU voltage [pu of 400 kV]"); ax.set_ylim(0, 1.22)
ax.set_title(f"{A.run}: voltage along Madrid - Aragon - Catalonia - border - CE; the minimum is the slip centre")
ax.grid(alpha=0.3); ax.legend(fontsize=8, loc="lower left"); fig.tight_layout(); fig.savefig(out, dpi=110); print("figure", out)
for x0 in A.at: pass
