r"""A PSCAD replay run overlaid on the report's digitised time series, drawn as lines (S31 sec 49, owner's request).

usage: python iberia_eq\pscad\report_overlay.py <tag> [--t0 12] [--tw 5] [--xlim 50 86] [--build build_<tag>.out]
Report data (data/targets_*.csv, digitised earlier, RUNLOG stage 0 sec 3; time in s after 12:32:00):
  Fig 3-7a / 3-7b (p.129)  400 kV maximum voltage; accumulated imbalance (generation loss + net load increase)
  Fig 1-10 (p.16)          Carmona 400 kV voltage; Iberian and CE frequency (50-95 s)
  Fig 3-5  (p.127)         Carmona 400 kV voltage
  Carmona (S32 sec 18, owner): two panels, each report figure as printed, never stitched (rms/carmona_ref.py):
    panel 1 Fig 1-8 (p.15) Carmona, r 0-78.8;  panel 2 Fig 3-7b (p.129), r 70-83.7, a Carmona-level trace (not the
    network maximum: [FR] p.123 PMU maxima 442.5 / 451.4 kV at r 77 / 78 are drawn against the model maximum instead).
    Model: bus CAR directly, no offset; only old cases without a CAR bus: WAN, and WAN - ZOFF (3.9 kV).
  Fig 4-89 / 4-90 (p.299)  PMU frequency; La Cereal (north of Madrid) voltage in pu
Model (report time r = (t - t0) * tw for r < 76 s, then real time):
  400 kV maximum over the Spanish buses (PMU, 3 cycles); bus WAN as the Carmona proxy
  mean / min / max machine frequency (SyncUnit speeds)
  RES generation lost since 12:32:00 in MW: each RES_Plant instance's ID * VD (pu) times its Sbase. Instances are
    matched to plant names by their TRIP signal (= the Main channel T_<name>) and, for those that never trip fully, by
    VD against their POI bus voltage (unique per bus once the tripped plants are removed). The loss therefore includes
    the drivers (ramp, 317 MW step, events 2a/2b) and the relay / aggregate trips, as the report's accumulated imbalance
    does (it also counts the net load increase, which the model carries as the 317 MW RES step).
  AC tie PFR and net AC + HVDC (0.2 s mean) against Fig 4-91 (Spain-France net exchange, PMU) and [CA] p.105
  frequency: only the Iberian machines (CE and Morocco machines, which end > 1 Hz from the median, are left out)
  --prefix <cold run>: for a snapshot restart, the cold run supplies the part before the snapshot
Writes figs/overlay_<tag>.png.
"""
import argparse, csv, os, re, sys
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from hvdc_model import hvdc_mw
from pmu import pmu as pmu50
def pmu(t, va, vb, vc, cycles=3, **k):
    """sec 96: magnitude = rms of the three phases over the same window. The 50 Hz correlation of pmu.py reads low when the frequency is off 50 Hz (8 % at 46 Hz). --pmu50 = old method."""
    q = pmu50(t, va, vb, vc, cycles=cycles, **k)
    if "--pmu50" in sys.argv: return q
    n = int(round(cycles / (50 * (t[1] - t[0])))); s = np.convolve(va ** 2 + vb ** 2 + vc ** 2, np.ones(n) / n, "full")[:len(t)]; q["V"] = np.sqrt(np.interp(q["t"], t, s)); return q
ap = argparse.ArgumentParser(); ap.add_argument("tag"); ap.add_argument("--t0", type=float, default=12.0); ap.add_argument("--tw", type=float, default=None)
ap.add_argument("--xlim", type=float, nargs=2, default=[50.0, 86.0]); ap.add_argument("--build")
ap.add_argument("--zoom", type=float, help="S32 sec 22 (owner): panels 2-5 (Fig 3-7b, frequency, imbalance, France) from this r to --xlim end; panel 1 (Fig 1-8) keeps --xlim; writes overlay_<tag>_z.png")
ap.add_argument("--prefix", help="cold run whose snapshot <tag> restarted from (e.g. rp6k): supplies the part before the snapshot")
ap.add_argument("--nosim", action="store_true", help="without the curves of the report's own simulation")
ap.add_argument("--score", help="S32 sec 30: append one line of report-error metrics to this file (response_surface.py)")
ap.add_argument("--full", action="store_true", help="sec 101: all report / model curves (default: one report curve and one model curve per panel, owner)"); ap.add_argument("--pmu50", action="store_true", help="sec 96: old voltage measure (fixed 50 Hz window)"); a = ap.parse_args()
import chain_of as _co                                            # S34 sec 153: staged runs find their own earlier stages; real time (tw 1)
if a.prefix is None:
    _p = _co.prefix(a.tag)
    if _p: a.prefix = ",".join(_p); print(f"auto prefix (build logs): {a.prefix}")
if a.tw is None: a.tw = 1.0 if a.prefix else 5.0
DATA = os.path.join(HERE, "..", "..", "data")
def rd(name):
    rows = list(csv.DictReader(open(os.path.join(DATA, name), encoding="utf-8")))
    return {k: np.array([float(r[k]) if r[k] not in ("", None) else np.nan for r in rows]) for k in rows[0] if k != "source"}
F37, F37b, F110, F35, F489, F490, F491 = (rd(f"targets_fig{n}.csv") for n in ("3-7a", "3-7b", "1-10", "3-5", "4-89", "4-90", "4-91"))
t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), a.tag), "v2")
for pfx in (a.prefix.split(",") if a.prefix else []):            # same build; S31 sec 70: comma list of earlier stages, latest first
    tp, cp = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), pfx), "v2"); m = tp < t[0]
    c = {k: np.r_[cp[k][m], c[k]] for k in c if k in cp}; t = np.r_[tp[m], t]
def RT(m): m = np.asarray(m, float); return np.where(m < a.t0 + 76 / a.tw, (m - a.t0) * a.tw, 76 + (m - a.t0 - 76 / a.tw))
r = RT(t)
# ---- voltages
SKIP = ("PT_N", "PT_S", "PS_PT", "FR", "MA", "MA_B", "FR_S", "CEW", "CEE")
VB = {}
for k in c:
    if k.startswith("V_") and k.endswith("[1]"):
        b = k[2:-3]
        if b in SKIP or b.startswith(("PS_", "CE", "Morocco")): continue
        q = pmu(t, c[f"V_{b}[1]"], c[f"V_{b}[2]"], c[f"V_{b}[3]"], cycles=3); VB[b] = np.interp(t, q["t"], q["V"])
Vmax = np.max(np.array(list(VB.values())), axis=0)
# ---- RES plants: name, bus, Sbase from the build log; instance mapping
blog = open(os.path.join(HERE, a.build or f"build_{a.tag}.out"), encoding="utf-8", errors="replace").read()
PL = {m.group(1): (m.group(2), float(m.group(4))) for m in re.finditer(r"RES (\S+)\s+at (\S+)\s+([\d.]+) MW\s+S\s+([\d.]+)", blog)}
inst = sorted({k.split(":")[0] for k in c if k.startswith("RES_Plant(")}, key=lambda x: int(x[10:-1]))
amap, used = {}, set()
for i in inst:                                                     # 1) by the trip signal
    tr = c[i + ":TRIP"]
    if tr.max() < 0.5: continue
    for nm in PL:
        if nm in used or f"T_{nm}" not in c: continue
        if np.max(np.abs(c[f"T_{nm}"] - tr)) < 1e-6: amap[i] = nm; used.add(nm); break
pre = (r >= -2) & (r <= 0)                                          # 2) by VD against the bus voltage before 12:32:00
for i in inst:
    if i in amap: continue
    vd = c[i + ":VD"][pre].mean(); best = None
    for nm, (bus, S) in PL.items():
        if nm in used: continue
        b = bus.replace("-", "_")
        if b not in VB: continue
        d = abs(VB[b][pre].mean() / 400 - vd)
        if best is None or d < best[0]: best = (d, nm)
    if best: amap[i] = best[1]; used.add(best[1])
P = {amap[i]: c[i + ":ID"] * c[i + ":VD"] * PL[amap[i]][1] for i in amap}
Ptot = sum(P.values()); k0 = np.argmin(abs(r - 0.0)); w = max(1, int(round(0.2 / np.median(np.diff(t)))))
sm = lambda x: np.convolve(x, np.ones(w) / w, mode="same")
loss = Ptot[k0] - sm(Ptot)
if a.prefix:   # S31 sec 70: staged runs are separate builds and PSCAD renumbers RES_Plant(k) per build, so per-instance channels
    # cannot be joined across stages. Index-free loss from Main channels: named trips T_<name> x plant MW + (1 - RF_g) x group
    # MW (ramp, 317/525 MW step, events 2a/2b, Table 3-1 losses on RF_S). Group MW from the build (twin print N 2622, S 12943, O 5025).
    PG = {"N": 2622.0, "S": 12943.0, "O": 5025.0}; MW = {"R1_Granada": 355, "R2_Badajoz4a": 582, "R3_Badajoz4b": 145, "R4_Badajoz5b1": 118,
          "R7_BadajozTS3": 108, "R6_Sevilla": 550, "R9_Cadiz": 153, "R8_Caceres": 78.5, "R5_Segovia": 117, "R10_Malaga": 154, "R11_Cuenca": 530}
    lt = sum(MW[n] * (c[f"T_{n}"] > 0.5) for n in MW if f"T_{n}" in c) + sum(PG[g] * (1 - c[f"RF_{g}"]) for g in PG if f"RF_{g}" in c)
    # S33 sec 29 (claude-mac): + zone-aggregate stage trips (T_A* stay 0; STGSH holds the share in service), from the run's own
    # stage record and build (res_loss.py). Before: left out, so the model curve went flat at ~r 79 while aggregates kept tripping.
    import res_loss; tq, cq = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), a.tag), "v2")
    rq, aq, rows = res_loss.agg_tripped_mw(a.tag, res_loss.build_of(a.tag), tq, cq)
    lt = lt.astype(float) + np.interp(t, tq, aq, left=0.0)
    loss = sm(lt); print(f"staged run: index-free loss (named trips + group factors + {len(rows)} tripping zone aggregates)")
print(f"{len(amap)} of {len(inst)} RES instances mapped; RES at 12:32:00 {Ptot[k0]:.0f} MW")
# ---- frequency
ins = sorted({k.split(":")[0] for k in c if k.startswith("SyncUnit(")}); F = np.array([c[i + ":Wspd"] for i in ins]) / (2 * np.pi)
ib = np.abs(F[:, -1] - np.median(F[:, -1])) < 1.0                    # Iberian machines: CE and Morocco stay apart after the separation
print(f"{ib.sum()} Iberian machines of {len(ins)} (left out: {[i for i, b in zip(ins, ib) if not b]})"); F = F[ib]
# ---- figure
fig, ax = plt.subplots(5, 1, figsize=(12, 18), sharex=not a.zoom)
CR, CM, CS = "#c0392b", "#1f4e79", "#e67e22"
s = (r >= a.xlim[0] - 2) & (r <= a.xlim[1])
sys.path.insert(0, os.path.join(HERE, "..", "rms")); import carmona_ref as CRF; _ZO = CRF.ZOFF   # S32 sec 18
def _carm(x, rt, rv, lab, lo, hi):
    x.plot(rt, rv, color=CR, lw=2.2, label=lab)
    m = s & (r >= lo) & (r <= hi)
    if "CAR" in VB:                                              # S32 sec 22: runs with the Carmona bus (patch_carmona.py)
        x.plot(r[m], VB["CAR"][m], color="#117a65", lw=1.6, label="Model: CAR (Carmona bus)")
    if "WAN" in VB and "CAR" not in VB:                          # owner (S32 sec 22): with a CAR bus, no WAN / offset workaround
        x.plot(r[m], VB["WAN"][m], color=CM, lw=1.3, label="Model: WAN (Carmona zone bus)")
        x.plot(r[m], VB["WAN"][m] - _ZO, color=CM, lw=1.0, ls="--", label=f"Model: WAN - {_ZO:.1f} kV (zone 413 vs Carmona 409.1 kV at 12:32:00)")
    x.set_ylabel("400 kV voltage [kV]")
x = ax[0]; _t, _v = CRF.fig18()
_carm(x, _t, _v, "Report: Carmona 400 kV (Fig 1-8, as printed; ends r 78.8)", -1e9, 78.8)
x.plot([64.66, 76.42, 77.52], [425.51, 427.59, 432.02], "k*", ms=10, label="Final Report Figs 3-27 / 3-28: Carmona PMU values")
if a.full: x.plot(F37["t_sim_s"], F37["Vmax_400kV"], color="#999", lw=1.0, label="Report: Fig 3-7a")
x.set_ylim(400, 470)
x = ax[1]; _t, _v = CRF.fig37b()
_carm(x, _t, _v, 'Report: Fig 3-7b as printed ("400 kV maximum", Carmona level; r 70-83.7)', 70, 1e9)
_t, _v = CRF.fig499(); _m = _t >= 70
x.plot(_t[_m], _v[_m], ".", color="#8e44ad", ms=4, alpha=0.6, label="Report: Fig 4-99 Carmona PMU (raster ~1.1 s/px, level check)")
x.plot(r[s & (r >= 70)], Vmax[s & (r >= 70)], color="#5d6d7e", lw=0.9, ls=":", label="Model: 400 kV maximum over all buses")
x.plot([77.0, 78.0], [442.5, 451.4], "*", color="#5d6d7e", ms=12, label="Final Report p.123: network-wide 400 kV maximum (any bus, not Carmona) - compare with the dotted model maximum")
if not a.nosim:                                                   # owner 2026-12-28 (sec 135): the report's own simulation in the same panels
    _q = {}
    for _d in csv.DictReader(open(os.path.join(HERE, "..", "..", "data", "targets_fig4-99_113.csv"), encoding="utf-8")):
        if _d["fig"] == "4-99" and _d["curve"] == "report model" and 70 <= float(_d["t_sim_s"]) <= a.xlim[1] + 1.5: _q.setdefault(float(_d["t_sim_s"]), []).append(float(_d["value"]))
    x.plot(sorted(_q), [np.mean(_q[k]) for k in sorted(_q)], color=CS, lw=1.6, ls="--", marker="o", ms=3, label="Report's simulation, Carmona (Fig 4-99, quasi-static model; one point per ~1.1 s)")
x.set_ylim(400, 500 if a.nosim else 515)
x = ax[2]
x.plot(F110["t_sim_s"], F110["f_iberia_Hz"], color=CR, lw=2.2, label="Report: Iberian frequency (Fig 1-10)")
if a.full: x.plot(F110["t_sim_s"], F110["f_CE_Hz"], color="#7f8c8d", lw=1.6, label="Report: CE frequency (Fig 1-10)")
if a.full: x.plot(F489["t_sim_s"], F489["f_pmu_Hz"], color="#e67e22", lw=1.4, label="Report: PMU frequency (Fig 4-89)")
if a.full: x.fill_between(r[s], F.min(0)[s], F.max(0)[s], color=CM, alpha=0.2, label="Model: Iberian machines min..max")
x.plot(r[s], F.mean(0)[s], color=CM, lw=1.3, label="Model: Iberian machine mean")
if not a.nosim: x.plot(F489["t_sim_s"], F489["f_sim_Hz"], color=CS, lw=1.6, ls="--", label="Report's simulation (Fig 4-89)")
for f_ in (49.5, 49.0, 48.0): x.axhline(f_, color="#aaa", lw=0.6, ls=":")
if a.full: x.plot([80.18, 80.5, 80.6, 80.76, 81.0, 81.38, 81.82, 82.04], [49.5, 49.3, 49.0, 48.8, 48.6, 48.4, 48.2, 48.0], "*", color=CR, ms=9,
       label="[FR] p.197-200 threshold crossings (text)")
x.set_ylabel("frequency [Hz]"); x.set_ylim(47.0, 50.6)
x = ax[3]
x.plot(F37["t_sim_s"], F37["cum_imbalance_MW"], color=CR, lw=2.2, label="Report: accumulated imbalance (Fig 3-7a)")
if a.full: x.plot(F37b["t_sim_s"], F37b["cum_imbalance_MW"], color=CR, lw=2.2, ls=":", label="Report: accumulated imbalance (Fig 3-7b)")
x.plot(r[s], loss[s], color=CM, lw=1.3, label="Model: RES generation lost since 12:32:00 (drivers + trips)")
x.set_ylabel("MW"); x.set_ylim(-200, 7000)
x = ax[4]
# Fig 3-5's P_exchange (4.1 -> 3.2 GW) is not the France AC tie (about 1 GW export before 12:32), so it is not drawn here
x.plot(F491["t_sim_s"], F491["P_pmu_MW"], color=CR, lw=2.2, label="Report: Spain-France net exchange AC + HVDC, PMU (Fig 4-91)")
if not a.nosim: x.plot(F491["t_sim_s"], F491["P_sim_MW"], color=CS, lw=1.6, ls="--", label="Report's simulation (Fig 4-91)")
if a.full: x.plot([80.26, 80.52], [0, 5587], "*", color=CR, ms=10, label="[CA] p.105 zero / export peak (text)")
if a.full: x.plot(r[s], sm(c["PFR"])[s], color=CM, lw=1.0, alpha=0.5, label="Model: AC tie PFR (0.2 s mean)")
x.plot(r[s], sm(c["PFR"] + hvdc_mw(t, c))[s], color=CM, lw=1.4, label="Model: net AC + HVDC (HVDC = model law V^2/VF^2 x MHV)")
if a.full: x.plot([79.62], [-3807], "*", color=CR, ms=10, label="[CA] p.105 net import peak 3,807 MW (text)")
if a.full: x.plot([79.62], [-4609], "v", color=CR, ms=10, label="[CA] AC import peak 12:33:19.62")
x.set_ylabel("France exchange [MW]"); x.set_xlabel("report time [s after 12:32:00]")
if not a.nosim: x.set_ylim(-4500, 8800)                         # room for the legend above the peaks
EV = [(57.22, "3"), (76.46, "4a"), (77.78, "5a2"), (78.95, "6b"), (79.62, "imp. peak"), (81.5, "FR sep.")]
for x in ax:
    x.grid(alpha=0.3); x.legend(fontsize=7, loc="upper left", ncol=2); x.set_xlim(*(a.xlim if (x is ax[0] or not a.zoom) else (a.zoom, a.xlim[1])))
    for tt, lab in EV: x.axvline(tt, color="#999", lw=0.6, ls="--")
for tt, lab in EV:
    if ax[1].get_xlim()[0] <= tt <= ax[1].get_xlim()[1]: ax[1].text(tt + 0.1, 498, lab, fontsize=7, color="#555", va="top")
ax[0].set_title(f"{a.tag} against the Final Report (model t0 {a.t0:g} s, report 0-76 s compressed {a.tw:g}x)")
out = os.path.join(HERE, "figs", f"overlay_{a.tag}{'_z' if a.zoom else ''}.png"); fig.tight_layout(); fig.savefig(out, dpi=100); print(out)

if a.score:   # S32 sec 30 (claude-mac): report-error metrics of this run, one line (response_surface.py reads them)
    car = VB["CAR"] if "CAR" in VB else 0.9913 * VB["WAN"]          # offline_car / sec 22: CAR = 0.9913 x WAN in builds without the bus
    def werr(rt, rv, lo, hi):
        m = (rt >= lo) & (rt < hi) & (rt <= r[-1]); e = np.interp(rt[m], r, car) - rv[m]
        return (e.mean(), np.sqrt((e ** 2).mean())) if m.any() else (np.nan, np.nan)
    t18, v18 = CRF.fig18(); t7b, v7b = CRF.fig37b(); M = {}
    M["e18"], M["r18"] = werr(t18, v18, 0, 78.8)
    for nm, lo, hi in (("a", 78, 80), ("b", 80, 81.4), ("c", 81.4, 83.7)): M["e" + nm], M["r" + nm] = werr(t7b, v7b, lo, hi)
    mk = (r >= 80) & (r <= 83.7); M["pk"] = car[mk].max() - v7b[(t7b >= 80) & (t7b <= 83.7)].max()
    fm = F.mean(0)
    for lv, rt in ((49.5, 80.18), (49.0, 80.60), (48.0, 82.04)):
        i = np.flatnonzero((fm < lv) & (r > 76)); M[f"f{lv:g}"] = r[i[0]] - rt if len(i) else np.nan
    i = np.flatnonzero((c["BRKFR"] > 0.5) & (r > 76)) if "BRKFR" in c else []; M["brk"] = r[i[0]] - 81.40 if len(i) else np.nan
    for x_ in (78, 79, 80, 81): M[f"lg{x_}"] = np.interp(x_, r, loss) - np.interp(x_, F37["t_sim_s"], F37["cum_imbalance_MW"])
    ex = sm(c["PFR"] + hvdc_mw(t, c)); m = (F491["t_sim_s"] >= 76) & (F491["t_sim_s"] <= 81.4) & np.isfinite(F491["P_pmu_MW"])
    M["exr"] = np.nan if not m.any() else np.sqrt(np.mean((np.interp(F491["t_sim_s"][m], r, ex) - F491["P_pmu_MW"][m]) ** 2))
    # border pole slips (S32 sec 30): AMC = angle MAD - CEW [deg] wraps through +-180 at each slip; report: exchange zero 80.26,
    # export peak 5,587 MW at 80.52 ([CA] p.105) = slip 1; ties open 81.40 (slip 2). sl1 / sl2 = model slip times (absolute r).
    if "AMC" in c:
        am = c["AMC"]; k_ = np.flatnonzero((np.abs(np.diff(am)) > 180) & (r[1:] > 78))
        k_ = [k for j, k in enumerate(k_) if j == 0 or r[k] - r[k_[j - 1]] > 0.2]
        M["sl1"] = r[k_[0]] if len(k_) else np.nan; M["sl2"] = r[k_[1]] if len(k_) > 1 else np.nan
    m = (r > 79.6) & (r < 81.3); i = np.flatnonzero(m & (ex > 0)); M["ex0"] = r[i[0]] - 80.26 if len(i) else np.nan
    M["expk"] = ex[m].max() - 5587.0; M["expt"] = r[m][np.argmax(ex[m])] - 80.52
    open(a.score, "a", encoding="utf-8").write(a.tag + " " + " ".join(f"{k}={v:.3f}" for k, v in M.items()) + "\n")
    print("score:", a.tag, {k: round(float(v), 2) for k, v in M.items()})
