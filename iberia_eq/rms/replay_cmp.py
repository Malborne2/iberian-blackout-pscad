r"""Pre-event minute: RMS twin replays (rms_replay.py) and PSCAD replay runs against the report (S31 sec 33).

usage: python iberia_eq\rms\replay_cmp.py --rms out_rp_v4b.npz [out_rp_v6i.npz ...] --pscad pm_v4b [...] [--t0 20 --tw 5]
                                          [--out iberia_eq/pscad/figs/rpcmp_<name>.png]
Report time r = (model t - t0) * tw for r < 76 s (the build_v2 replay map). Panels:
  1 total export to France = AC tie + HVDC (twin: Ptie + 1,000 MW while the HVDC load is on; PSCAD: PFR + 1000 MHV,
    0.2 s mean); report: [CA] p.104 total export 1,500 -> 450 -> 0 MW at 12:32:00 / 12:32:56.5 / 12:32:58
  2 Spanish 400 kV bus voltage max and mean (twin: |V| per bus; PSCAD: PMU 3-cycle per bus; 24 buses less PT / FR / MA /
    CE); report: Fig 3-7a 400 kV maximum 421.8 kV at 57.2 s, 427.8 / 432.7 / 435.6 / 441.6 kV at 76.0 / 76.9 / 77.6 / 78.4 s
  3 RES driver factors RF_N / RF_S (twin series; PSCAD channels)
Prints, per series, the values at r = 0 and r = 56 s and their change (export, Vmax, Vmean).
"""
import argparse, os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "pscad"))
ap = argparse.ArgumentParser(); ap.add_argument("--rms", nargs="*", default=[]); ap.add_argument("--pscad", nargs="*", default=[])
ap.add_argument("--t0", type=float, default=20.0); ap.add_argument("--tw", type=float, default=5.0); ap.add_argument("--out"); a = ap.parse_args()
TC = 76.0
def RT(m): m = np.asarray(m, float); return np.where(m < a.t0 + TC / a.tw, (m - a.t0) * a.tw, TC + (m - a.t0 - TC / a.tw))
SKIP = ("PT_N", "PT_S", "PS_PT", "FR", "MA", "MA_B", "Morocco_term", "CEW", "CEE")
def es(names): return [i for i, b in enumerate(names) if b.replace("-", "_").replace(" ", "_") not in SKIP and not b.startswith(("PS-", "PS_", "CE"))]
S = []
for f in a.rms:
    o = dict(np.load(f if os.path.isabs(f) else os.path.join(HERE, f))); i = es(list(o["buses"])); V = o["V"][:, i]
    hv = np.ones_like(o["t"])                                               # HVDC on in the pre-event minute
    S.append((os.path.basename(f), RT(o["t"]), o["Ptie"] + 1000.0 * hv, V.max(1), V.mean(1), o.get("RF_N"), o.get("RF_S")))
if a.pscad:
    from legacy_out import load
    from pmu import pmu
    for tag in a.pscad:
        t, c = load(os.path.join(r"C:\PSCAD_work\v2_runs", tag), "v2"); g = lambda n: next((c[k] for k in c if k == n or k.endswith(":" + n)), None)
        Vs = []
        for k in c:
            if k.startswith("V_") and k.endswith("[1]"):
                b = k[2:-3]
                if b in SKIP or b.startswith(("PS_", "CE")): continue
                r = pmu(t, c[f"V_{b}[1]"], c[f"V_{b}[2]"], c[f"V_{b}[3]"], cycles=3); Vs.append(np.interp(t, r["t"], r["V"]))
        Vs = np.array(Vs); pfr, mhv = g("PFR"), g("MHV")
        exp = np.convolve(pfr + 1000.0 * (mhv if mhv is not None else 1.0), np.ones(200) / 200, mode="same")
        S.append((tag, RT(t), exp, Vs.max(0), Vs.mean(0), g("RF_N"), g("RF_S")))
fig, ax = plt.subplots(3, 1, figsize=(12, 11), sharex=True)
for j, (nm, r, ex, vmax, vmean, rfn, rfs) in enumerate(S):
    col = plt.get_cmap("tab10")(j); s = (r >= -2) & (r <= 77)
    ax[0].plot(r[s], ex[s], color=col, lw=1.3, label=nm); ax[1].plot(r[s], vmax[s], color=col, lw=1.3, label=f"{nm} max"); ax[1].plot(r[s], vmean[s], color=col, lw=0.9, ls="--", label=f"{nm} mean")
    if rfn is not None: ax[2].plot(r[s], rfn[s], color=col, lw=1.0, label=f"{nm} RF_N"); ax[2].plot(r[s], rfs[s], color=col, lw=1.0, ls="--", label=f"{nm} RF_S")
    i0, i1 = np.argmin(abs(r - 0)), np.argmin(abs(r - 56))
    print(f"{nm:18s} export {ex[i0]:7.0f} -> {ex[i1]:7.0f} MW ({ex[i1] - ex[i0]:+6.0f}); Vmax {vmax[i0]:6.1f} -> {vmax[i1]:6.1f} kV ({vmax[i1] - vmax[i0]:+5.1f}); "
          f"Vmean {vmean[i0]:6.1f} -> {vmean[i1]:6.1f} kV ({vmean[i1] - vmean[i0]:+5.1f})")
ax[0].plot([0, 56.5, 58], [1500, 450, 0], "k*", ms=10, label="[CA] p.104 total export"); ax[0].set_ylabel("export to France\nAC + HVDC [MW]")
ax[1].plot([57.2, 76.0, 76.9, 77.6, 78.4], [421.8, 427.8, 432.7, 435.6, 441.6], "k*", ms=10, label="[FR] Fig 3-7a 400 kV max")
ax[1].set_ylabel("Spanish 400 kV |V| [kV]"); ax[2].set_ylabel("RES driver factor"); ax[2].set_xlabel("report time [s after 12:32:00]")
for x in ax: x.grid(alpha=0.3); x.legend(fontsize=7, ncol=2); x.axvline(57.22, color="r", lw=0.6, ls="--")
ax[0].set_title("Pre-event minute 12:32:00-12:33:16: twin replay and PSCAD vs the report")
out = a.out or os.path.join(HERE, "..", "pscad", "figs", "rpcmp_" + "_".join([os.path.splitext(os.path.basename(f))[0] for f in a.rms] + a.pscad) + ".png")
fig.tight_layout(); fig.savefig(out, dpi=100); print(os.path.abspath(out))
