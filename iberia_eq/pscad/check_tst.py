r"""Check the defence-plan logic tests against their design (S30 sec 26): tst_f3 (FTEST ramp) and tst_v3 (VTEST ramp).

usage: python iberia_eq\pscad\check_tst.py [--f tst_f3] [--v tst_v3]
FTEST is added to every under-frequency stage input (build_v2.py ufstage): stage fires when f_meter + FTEST < thr for
`delay` s (integral 0..1 with T = delay, latched by compare 0.999). Expected fire time = first t where the measured
input (meter f + FTEST, here meter f ~ 50 Hz) crosses thr, + delay. Recorded channels: BRKM1 (49.5), BRKM3 (49.8),
BRKMA (49.4, 50 ms), M_ES / M_PT (load factors = 1 - sum of fired shed fractions; final values printed vs design).
VTEST is added to every rooftop-PV voltage input: PVF_MAD / PVF_CAT = 1 + PV tripped / load, latched upwards.
Third panel: the real machine frequency and the France tie P of the FTEST run.
Writes figs/check_<f>_<v>.png.
"""
import argparse, os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from legacy_out import load

ap = argparse.ArgumentParser(); ap.add_argument("--f", default="tst_f3"); ap.add_argument("--v", default="tst_v3"); a = ap.parse_args()
R = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs")
LOAD_ES, LOAD_PT = 25240.0, 5865.0                    # as build_v2.py
ES = [(49.0, 0.040), (48.8, 0.056), (48.6, 0.053), (48.4, 0.051), (48.2, 0.044), (48.0, 0.043), (49.3, 588.0 / LOAD_ES)]
PT = [(49.0, 315), (48.8, 293), (48.6, 315), (48.4, 323), (48.2, 282), (48.0, 427), (49.2, 218), (49.8, -321), (49.5, -575)]

def first(t, x, cond):
    on = cond(x); return float(t[int(np.argmax(on))]) if on.any() else None

t, d = load(os.path.join(R, a.f), "v2"); ft = d["FTEST"]
def fexp(thr, delay):                                  # meter assumed 50.000 Hz: test input = 50 + FTEST
    c = first(t, ft, lambda x: 50.0 + x < thr); return None if c is None else c + delay
print(f"{a.f}: FTEST {ft.min():.3f} Hz at end; fire time measured vs expected (meter at 50 Hz)")
for ch, thr, dl in (("BRKM3", 49.8, 0.15), ("BRKM1", 49.5, 0.15), ("BRKMA", 49.4, 0.05)):
    m = first(t, d[ch], lambda x: x > 0.5); e = fexp(thr, dl)
    print(f"  {ch:6s} {thr} Hz: {m if m is None else round(m, 3)} s vs {None if e is None else round(e, 3)} s")
for ch, lst, base in (("M_ES", [(th, f) for th, f in ES], 1.0), ("M_PT", [(th, mw / LOAD_PT) for th, mw in PT], 1.0)):
    x = d[ch]; steps = np.flatnonzero(np.abs(np.diff(x)) > 1e-4)
    reached = [(th, f) for th, f in lst if 50.0 + ft.min() < th]
    fin_e = base - sum(f for _, f in reached)
    print(f"  {ch}: final {x[-1]:.4f} vs design {fin_e:.4f}; {len(steps)} steps at t = {[round(float(t[i + 1]), 3) for i in steps]}")
    print(f"        expected steps at {sorted(round(fexp(th, 0.15), 3) for th, _ in reached)}")

tv, dv = load(os.path.join(R, a.v), "v2"); vt = dv["VTEST"]
print(f"{a.v}: VTEST {vt.max():.4f} pu at end (onset {first(tv, vt, lambda x: x > 1e-6)} s)")
for ch in ("PVF_MAD", "PVF_CAT", "M_ES"):
    x = dv[ch]; print(f"  {ch}: start {x[0]:.4f}, at 10 s {x[np.searchsorted(tv, 10.0)]:.4f}, end {x[-1]:.4f}, max {x.max():.4f}")

fig, ax = plt.subplots(3, 1, figsize=(10, 11))
ax[0].plot(t, 50 + ft, "k", lw=1, label="50 + FTEST [Hz]"); ax0 = ax[0].twinx()
for ch in ("BRKM3", "BRKM1", "BRKMA"): ax0.plot(t, d[ch], lw=1.2, label=ch)
for ch in ("M_ES", "M_PT"): ax0.plot(t, d[ch], lw=1.5, label=ch)
ax[0].set_ylabel("test frequency [Hz]"); ax0.set_ylabel("stage state / load factor")
ax[0].legend(loc="lower left"); ax0.legend(loc="center left"); ax[0].set_title(f"{a.f}: under-frequency stages")
ax[0].set_xlim(9, t[-1]); ax[0].grid(alpha=.3)
ax[1].plot(tv, vt, "k", lw=1, label="VTEST [pu]"); ax1 = ax[1].twinx()
for ch in ("PVF_MAD", "PVF_CAT"): ax1.plot(tv, dv[ch], lw=1.2, label=ch)
ax[1].set_ylabel("VTEST [pu]"); ax1.set_ylabel("zone load factor (rooftop PV)"); ax[1].set_xlabel("t [s]")
ax[1].legend(loc="upper left"); ax1.legend(loc="center left"); ax[1].set_title(f"{a.v}: rooftop PV band"); ax[1].grid(alpha=.3)
W = np.array([d[k] for k in d if k.startswith("SyncUnit") and k.endswith(":Wspd")]) / (2 * np.pi)   # rad/s -> Hz
ax[2].plot(t, W.mean(0), "k", lw=1.2, label="mean machine f [Hz]"); ax[2].fill_between(t, W.min(0), W.max(0), color="grey", alpha=.3, label="min-max")
ax2 = ax[2].twinx(); ax2.plot(t, d["PFR"], "tab:red", lw=.8, label="P France tie [MW]"); ax2.set_ylabel("P France [MW]")
ax[2].set_ylim(49.5, 52); ax[2].set_xlim(9, t[-1]); ax[2].set_ylabel("real frequency [Hz]"); ax[2].set_xlabel("t [s]")
ax[2].legend(loc="upper left"); ax2.legend(loc="lower right"); ax[2].grid(alpha=.3)
ax[2].set_title(f"{a.f}: real grid response to the stage actions (pump trips -> over-frequency, France tie slips)")
fig.tight_layout(); out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "figs", f"check_{a.f}_{a.v}.png")
fig.savefig(out, dpi=110); print(out)
