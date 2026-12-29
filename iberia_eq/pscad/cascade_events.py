r"""Cascade summary of a PSCAD replay run against the report (S31 sec 44): trips, frequency crossings, voltages, losses.

usage: python iberia_eq\pscad\cascade_events.py <tag> [--t0 12] [--tw 5] [--twin iberia_eq\rms\sweep\rp_t12_ag6.log]
Report time r = (t - t0) * tw for r < 76 s, then real time. Prints:
  * first time each trip signal is set: T_<plant> (RES relays / forced), BRKM1 / BRKM3 / BRKMA / BRKFR;
  * mean machine frequency crossings of 49.5 / 49.0 / 48.0 Hz (report 80.18 / 80.6 / 82.04 s, [FR] p.197-200);
  * 400 kV max (PMU, 3 cycles, ten Spanish buses) at report times, against Fig 3-7a;
  * RES lost since 76 s (sum of the RES_Plant ID * VD * Sbase) against Fig 3-7a's accumulated imbalance;
  * peak AC import (PFR) before the separation, against [CA] 4,609 MW at 79.62 s.
With --twin, the twin's cascade lines (rms_replay.py --cascade) are printed alongside.
"""
import argparse, csv, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("tag"); ap.add_argument("--t0", type=float, default=12.0); ap.add_argument("--tw", type=float, default=None)
ap.add_argument("--twin"); ap.add_argument("--prefix", help="earlier stages of a staged run, latest first, comma list (S31 sec 67)"); a = ap.parse_args()
import chain_of as _co                                            # S34 sec 153: staged runs find their own earlier stages; real time (tw 1)
if a.prefix is None:
    _p = _co.prefix(a.tag)
    if _p: a.prefix = ",".join(_p); print(f"auto prefix (build logs): {a.prefix}")
if a.tw is None: a.tw = 1.0 if a.prefix else 5.0
t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), a.tag), "v2")
for pfx in (a.prefix.split(",") if a.prefix else []):            # S31 sec 70: join earlier stages (latest first)
    tp, cp = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), pfx), "v2"); m = tp < t[0]
    c = {k: np.r_[cp[k][m], c[k]] for k in c if k in cp}; t = np.r_[tp[m], t]
def RT(m): m = np.asarray(m, float); return np.where(m < a.t0 + 76 / a.tw, (m - a.t0) * a.tw, 76 + (m - a.t0 - 76 / a.tw))
r = RT(t); ok = np.isfinite(r)
print(f"{a.tag}: t {t[0]:.2f} .. {t[-1]:.2f} s = report {float(r[0]):.2f} .. {float(r[-1]):.2f} s (t0 {a.t0:g}, tw {a.tw:g})")
ev = []
for k in sorted(k for k in c if k.startswith("T_")) + ["BRKM1", "BRKM3", "BRKMA", "BRKFR"]:
    x = c.get(k)
    if x is not None and (x > 0.5).any(): ev.append((float(r[np.where(x > 0.5)[0][0]]), k[2:] if k.startswith("T_") else k))
print("trips (report time):"); [print(f"  {e[0]:7.2f}  {e[1]}") for e in sorted(ev)]
ins = sorted({k.split(":")[0] for k in c if k.startswith("SyncUnit(")}); F = np.array([c[i + ":Wspd"] for i in ins]) / (2 * np.pi)
kg = min(int(np.searchsorted(np.asarray(r, float), 82.5)), F.shape[1] - 1); ib = np.abs(F[:, kg] - np.median(F[:, kg])) < 1.0   # at r 82.5: after the separation, before the collapse (sec 168)
#                   # S31 sec 49: Iberian machines only (CE, Morocco left out)
F = F[ib].mean(0) if ib.sum() < len(ins) else F.mean(0)
for thr, rep in ((49.5, 80.18), (49.0, 80.6), (48.0, 82.04)):
    k = np.where(F < thr)[0]; print(f"  f < {thr}: " + (f"{float(r[k[0]]):.2f}" if len(k) else "never") + f"   (report {rep})")
V = []
for b in ("GRA", "BAD", "BAD_TS", "WAN", "WAN_TS", "SCE", "MAD", "CAT", "CAC", "SE", "VAL"):
    if f"V_{b}[1]" in c:
        q = pmu(t, c[f"V_{b}[1]"], c[f"V_{b}[2]"], c[f"V_{b}[3]"], cycles=3); V.append(np.interp(t, q["t"], q["V"]))
V = np.array(V)
F37 = list(csv.DictReader(open(os.path.join(HERE, "..", "..", "data", "targets_fig3-7a.csv"))))
tr = np.array([float(x["t_sim_s"]) for x in F37]); vr = np.array([float(x["Vmax_400kV"]) for x in F37]); cr = np.array([float(x["cum_imbalance_MW"]) for x in F37])
res = sorted({k.split(":")[0] for k in c if k.startswith("RES_Plant(")})
sb = {}
for line in open(os.path.join(HERE, f"build_{a.tag}.out"), encoding="utf-8", errors="replace") if os.path.exists(os.path.join(HERE, f"build_{a.tag}.out")) else []:
    pass
P = sum(c[i + ":ID"] * c[i + ":VD"] for i in res)                          # pu-weighted proxy without Sbase (same for all)
k76 = np.argmin(abs(r - 76))
print("report time | 400 kV max model / report | AC tie PFR (0.2 s mean)")
for rr in (0, 56, 57.5, 76, 77, 78, 79, 79.62, 80.5, 81.5):
    k = np.argmin(abs(r - rr)); pf = np.mean(c["PFR"][max(0, k - 100):k + 100]) if "PFR" in c else np.nan
    print(f"  {rr:6.2f} | {V[:, k].max():6.1f} / {np.interp(rr, tr, vr):6.1f} | {pf:7.0f}")
s = (r > 70) & (r < 81.5); print(f"peak AC import before separation: {-c['PFR'][s].min():.0f} MW (report 4,609 at 79.62)" if "PFR" in c and s.any() else "")
if a.twin:
    print(f"twin ({a.twin}):")
    for ln in open(a.twin, encoding="utf-8"):
        if re.match(r"\s+[\d.]+ s \(r", ln) or "out-of-step" in ln: print("  " + ln.strip())
