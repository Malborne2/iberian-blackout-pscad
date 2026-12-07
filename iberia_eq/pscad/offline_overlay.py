r"""Offline model vs report figure (RUNLOG S32 sec 18, agent claude-mac): the fullnet_swing.py counterpart of report_overlay.py.

usage: python iberia_eq/pscad/offline_overlay.py <dump.npz> [<dump.npz> ...] --out figs/offline_<tag>.png [--labels a,b,..]
Input: FULLNET_DUMP files (fullnet_swing.py with relay=1 for the relay row). Panels: Iberian frequency (model MAD, the PSCAD run
the model starts from, Fig 1-10 and the report's 49.5 / 49 / 48 Hz times); WAN (Carmona zone bus) against Fig 1-8 as printed
(r <= 78.8); WAN against Fig 3-7b as printed (Carmona level, r 70-83.7) with the [FR] p.123 PMU network maxima against the
model maximum; named relay times (model, PSCAD, Table 3-3). Fig 1-10's voltage is not used (+5.7 kV offset, S32 sec 18).
"""
import argparse, csv, os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, "..", "..", "data")
ap = argparse.ArgumentParser(); ap.add_argument("dumps", nargs="+"); ap.add_argument("--out", required=True); ap.add_argument("--labels")
ap.add_argument("--xlim", default="76,80"); A = ap.parse_args()
def rd(n): return list(csv.DictReader(open(os.path.join(DATA, f"targets_fig{n}.csv"), encoding="utf-8")))
def col(rows, k): return np.array([float(x[k]) if x.get(k) not in (None, "") else np.nan for x in rows])
F110 = rd("1-10")
sys.path.insert(0, os.path.join(HERE, "..", "rms")); import carmona_ref as CRF       # S32 sec 18: Fig 1-8 and Fig 3-7b, as printed
REPT = {"R2_Badajoz4a": 76.443, "R3_Badajoz4b": 76.820, "R4_Badajoz5b1": 77.520, "R6_Sevilla": 77.780, "R5_Segovia": 77.940,
        "R7_BadajozTS3": 78.360, "R8_Caceres": 78.410, "R9_Cadiz": 78.680, "R10_Malaga": 78.846, "R11_Cuenca": 78.951}
ES = ["WAN", "WAN-TS", "BAD", "BAD-TS", "CAC", "SCE", "GRA", "MAD", "CYL", "NW", "N", "ARA", "CAT", "CAT-S", "VAL", "SE"]
labels = A.labels.split(",") if A.labels else [os.path.splitext(os.path.basename(f))[0] for f in A.dumps]
x0, x1 = (float(v) for v in A.xlim.split(","))
CR, CP = "#c0392b", "#7f8c8d"; CM = ["#2471a3", "#27ae60", "#8e44ad", "#d68910", "#17a589"]
fig, ax = plt.subplots(4, 1, figsize=(12, 13), sharex=True, gridspec_kw={"height_ratios": [1, 1, 1, 0.9]})
W18 = lambda t: t <= 78.8
d0 = np.load(A.dumps[0]); t0 = d0["t"]
ax[0].plot(F110["t_sim_s"] if False else col(F110, "t_sim_s"), col(F110, "f_iberia_Hz"), color=CR, lw=2.2, label="Report: Iberian frequency (Fig 1-10)")
if "rec_f" in d0.files: ax[0].plot(d0["rec_f_t"], d0["rec_f"], color=CP, lw=1.4, ls="--", label="PSCAD run (MAD)")
for x, fl in ((80.18, 49.5), (80.60, 49.0), (82.04, 48.0)): ax[0].plot(x, fl, "o", color=CR, ms=7)
vm = lambda d, p: np.max(np.array([d[p + b] for b in ES if p + b in d.files]), axis=0)
ax[1].plot(*CRF.fig18(), color=CR, lw=2.2, label="Report: Carmona 400 kV (Fig 1-8, as printed)")
ax[1].plot(t0[W18(t0)], d0["rec_WAN"][W18(t0)], color=CP, lw=1.4, ls="--", label="PSCAD run: WAN (Carmona zone)")
ax[2].plot(*CRF.fig37b(), color=CR, lw=2.2, label='Report: Fig 3-7b as printed ("400 kV maximum", Carmona level)')
ax[2].plot(t0, d0["rec_WAN"], color=CP, lw=1.4, ls="--", label="PSCAD run: WAN")
ax[2].plot(t0, vm(d0, "rec_"), color=CP, lw=0.8, ls=":", label="PSCAD run: maximum over all buses")
ax[2].plot([77.0, 78.0], [442.5, 451.4], "*", color="#5d6d7e", ms=12, label="[FR] p.123 PMU network maximum (vs model maximum)")
names = sorted(REPT, key=REPT.get)
for j, nm in enumerate(names):
    ax[3].plot(REPT[nm], j, "o", color=CR, ms=9, label="Report (Table 3-3)" if j == 0 else None)
    if f"rectrip_{nm}" in d0.files: ax[3].plot(float(d0[f"rectrip_{nm}"]), j, "s", mfc="none", color=CP, ms=9, label="PSCAD run" if j == 0 else None)
for k, (f, lb) in enumerate(zip(A.dumps, labels)):
    d = np.load(f); c = CM[k % len(CM)]
    if "f_mad" in d.files: ax[0].plot(d["f_t"], d["f_mad"], color=c, lw=1.3, label=f"Offline: {lb}")
    ax[1].plot(d["t"][W18(d["t"])], d["mod_WAN"][W18(d["t"])], color=c, lw=1.3, label=f"Offline: {lb} WAN")
    ax[2].plot(d["t"], d["mod_WAN"], color=c, lw=1.3, label=f"Offline: {lb} WAN")
    ax[2].plot(d["t"], vm(d, "mod_"), color=c, lw=0.8, ls=":", label=f"Offline: {lb} maximum")
    for j, nm in enumerate(names):
        if f"trip_{nm}" in d.files and np.isfinite(d[f"trip_{nm}"]): ax[3].plot(float(d[f"trip_{nm}"]), j + 0.15 * (k + 1), "^", color=c, ms=8, label=f"Offline: {lb}" if j == 0 else None)
ax[0].set_ylabel("Hz"); ax[0].set_ylim(47.5, 50.3); ax[1].set_ylabel("kV"); ax[1].set_ylim(415, 465); ax[2].set_ylabel("kV"); ax[2].set_ylim(400, 490)
ax[3].set_yticks(range(len(names))); ax[3].set_yticklabels([n.split("_")[1] for n in names]); ax[3].set_xlabel("report time r [s]")
for x_, tt in zip(ax, ("Iberian frequency", "Carmona vs WAN: Fig 1-8 (ends r 78.8)", "Carmona vs WAN: Fig 3-7b (r 70-83.7)", "Named RES relay trips")):
    x_.set_title(tt, loc="left", fontsize=10); x_.grid(alpha=0.3); x_.legend(fontsize=7.5, loc="best"); x_.set_xlim(x0, x1)
fig.suptitle("Offline whole-network model (fullnet_swing.py) vs report", fontsize=12); fig.tight_layout()
fig.savefig(A.out, dpi=100); print(A.out)
