"""Relay settings before a PSCAD run: each plant's voltage path is predicted offline (swing_free.py) and the threshold and delay are read from it. (RUNLOG sec 51, agent claude-paper)
usage: relay_precal.py <base run> --var "cew=24,..." [--test <run>]
  <base run>  PSCAD stage-C record that gives the start state; --var = the design change (keys of swing_free.py)
  --test RUN  blind test: trips at the times of RUN, then predicted voltages and settings against its record
  default     named plants at their report times (Table 3-3 of the Final Report); area plants as in the base record
  --area      area plants at the times of AREA (Fig 3-7b loss curve less the named plants), and a delay for their stages 2 and 3 (sec 53)
Predicted voltage = the model's own (--off none, default) or with the error of the base run added (--off path; tested, not better).
Granada and Badajoz 4a trip before or just after the start of the model: take them from the stage-B record (granada_vt1.py, relay_refit_one.py).
An aid only: PSCAD confirms every setting (one run with the normal calibration, one with these values)."""
import argparse, os, re, sys, numpy as np
from concurrent.futures import ProcessPoolExecutor
import swing_free as sf
from legacy_out import load
REP = {"R2_Badajoz4a": 76.443, "R3_Badajoz4b": 76.82, "R4_Badajoz5b1": 77.52, "R6_Sevilla": 77.78, "R5_Segovia": 77.94, "R7_BadajozTS3": 78.36, "R8_Caceres": 78.41, "R9_Cadiz": 78.68, "R10_Malaga": 78.846, "R11_Cuenca": 78.951}
# area plants: stage that trips, target time. Loss curve of Fig 3-7b less the named plants: +1.4 GW by r 79.4, nothing to 80.0, +1.5 GW by 80.5; southern Portugal at 81.0 (Table 3-3: 1,073 MW, 12:33:21.000)
AREA = {("A2_BAD", 2): 79.20, ("A3_CAC", 2): 79.40, ("A4_SCE", 3): 80.10, ("A1_WAN", 3): 80.20, ("A5_GRA", 3): 80.35, ("A2_BAD", 3): 80.70, ("A3_CAC", 3): 80.90, ("A8_PTS", 2): 81.00}
RIP = {2: .0045, 3: -.003}   # stages 2 and 3 compare the unfiltered voltage: ripple works as an offset on the 20 ms mean [pu]; stage 2 has no hysteresis, stage 3 has 5 % (four records, sec 53)
def area_steps(D):
    """AREA as (time, plant, remaining share)"""
    Z = {z["name"]: z for z in D["R"]}; left, out = {}, []
    for (n, s), t in sorted(AREA.items(), key=lambda q: q[1]): left[n] = left.get(n, 1.0) - float(Z[n][f"Share{s}"]); out.append((t, n, round(left[n], 3)))
    return out
def rec_vdf(run, D):
    """recorded relay voltage per plant name, 20 ms mean, on the 10 ms output grid of the model"""
    t, c = load(os.path.join(os.environ["PSCAD_RUNS"], run), "v2"); r = t - 12; mp = open(os.path.join(os.environ["PSCAD_CASES"], sf.case_of(run), "v2.gf81_x86", "v2.map"), encoding="latin-1").read()
    od = list(dict.fromkeys(re.findall(r'Path="Main\(0\)\\(RES_Plant\(\d+\)):', mp))); g = np.arange(76.2, 81.2, .01)
    return g, {z["name"]: np.interp(g, r, np.convolve(c[u + ":VDF"], np.ones(20) / 20, "same")) for u, z in zip(od, D["R"])}
def steps(D):
    """trip times of a record: (time, plant, remaining share)"""
    out = []
    for z in D["R"]:
        q = z["sh"] / max(z["sh"][0], 1e-6); out += [(float(D["g"][k]), z["name"], float(max(0, q[k + 1]))) for k in np.flatnonzero(np.diff(q) < -.01)]
    return sorted(out)
def job(a):
    run, var, st, r1 = a; D = sf.prep(run)
    if st: D["STEP"] = st
    q = sf.simulate(D, var, r1); g = np.arange(76.2, 81.2, .01); return {z["name"]: np.interp(g, q["o"][:, 0], q["VD"][:, i]) for i, z in enumerate(D["R"])} if "o" in q and "VD" in q else q
PUB = ("R6_Sevilla", "R8_Caceres", "R10_Malaga")   # threshold published in [FR] and used as published (SOURCES.md sec 21): only the delay may move
DEL = {"R11_Cuenca": (1.2,)}   # delay published ([FR], SOURCES.md sec 21): only the threshold may move
PLAIN = ("R10_Malaga", "R11_Cuenca", "R5_Segovia")   # no hysteresis (key hyplain); all others reset only below 0.95 of the threshold ([FR] p. 157, patch_hyst.py)
def trip(g, v, vt, td, hy=False):
    """on-delay relay; the timer resets below the threshold, with hy below 0.95 of it"""
    n, on = 0, False
    for i, x in enumerate(v):
        on = x > vt or (hy and on and x > .95 * vt); n = n + 1 if on else 0
        if n * .01 >= td: return g[i]
def lag(v, T, dt=.01):
    """first-order lag, starts settled"""
    y, k = np.array(v, float), 1 - np.exp(-dt / T)
    for i in range(1, len(y)): y[i] = y[i - 1] + k * (v[i] - y[i - 1])
    return y
def delay_only(g, v, t0, vt, hy):
    """the delay that trips at t0 with a fixed threshold; None if the relay has not picked up at t0"""
    t1, on = None, False
    for i in range(np.searchsorted(g, t0)):
        was, on = on, v[i] > vt or (hy and on and v[i] > .95 * vt)
        if on and not was: t1 = g[i]
    return round(float(t0 - t1), 2) if on and t1 > g[0] else None
def setting(g, v, t0, hy, tds=np.arange(.1, 3.01, .05), tol=.2):
    """threshold and delay for a trip at t0. Plain relay: it trips when the lowest voltage over the delay first exceeds the threshold; with
    hysteresis: one delay after the first crossing. For each delay, all thresholds that trip within +-tol s of t0 form a band. The widest band
    is chosen, and its centre is the threshold: it accepts the largest voltage error. returns (half band pu, delay, threshold)"""
    best = None
    for td in tds:
        n = int(round(td / .01))
        if np.searchsorted(g, t0 - tol) - n < 1: continue
        lo = v if hy else np.lib.stride_tricks.sliding_window_view(v, n + 1).min(1); R = np.maximum.accumulate(lo); f = lambda t: R[np.clip(np.searchsorted(g, t) - n, 0, len(R) - 1)]
        c = (.5 * (f(t0 + tol) - f(t0 - tol)), float(td), float(.5 * (f(t0 + tol) + f(t0 - tol))))
        if c[0] > 0 and (best is None or c[0] > best[0]): best = c
    return best
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("base"); ap.add_argument("--var", default=""); ap.add_argument("--test"); ap.add_argument("--area", action="store_true"); ap.add_argument("--off", default="none", choices=["none", "path"]); ap.add_argument("--vmf", type=float, default=0.0, metavar="S", help="stages 2 and 3 read VMF (patch_vmf.py, v93 on): lag of the relay voltage [s], no ripple offset (sec 99)"); A = ap.parse_args(); var = {k: float(v) for k, v in (z.split("=") for z in A.var.split(",") if z)}
    D = sf.prep(A.base); g, vr = rec_vdf(A.base, D); st = steps(D)
    if A.test: T = sf.prep(A.test); st = steps(T); _, vt_ = rec_vdf(A.test, T); t0 = {n: t for t, n, q in st if n in REP and q < .01}
    else: st = sorted([(REP[n], n, 0.0) for n in REP] + (area_steps(D) if A.area else [x for x in st if x[1] not in REP])); t0 = REP
    with ProcessPoolExecutor(2) as ex: m0, m1 = ex.map(job, [(A.base, {"marec": 1}, None, 81.25), (A.base, var, st, 81.25)])
    if "err" in m1 or "err" in m0: sys.exit(str(m1)[:200])
    tb = {n: t for t, n, q in steps(D) if q < .01}; b = {}
    for n in vr:
        x = vr[n] - m0[n]; x = 0 * x if A.off == "none" else x; c = np.cumsum(np.r_[0, x]); i = np.arange(len(x)); j = np.maximum(i - 29, 0); y = (c[i + 1] - c[j]) / (i + 1 - j); k = min(np.searchsorted(g, tb.get(n, 79.5)), len(g) - 1); y[k:] = y[k]; b[n] = y
    P = {n: m1[n] + b[n] for n in m1}; e, et = [], []; bt = {z["name"]: z["Tt1"] for z in D["R"]}
    Z = {z["name"]: z for z in D["R"]}; rv, rt = [], []
    print("plant          trip at | present setting -> predicted trip | setting for this design (half band)" + (" | predicted - recorded voltage at the trip, rms before it [kV] | trip in the record: present, new" if A.test else ""))
    for n in sorted(t0, key=t0.get):
        hy = n not in PLAIN; v0, d0 = float(Z[n]["Vt1"]), float(Z[n]["Tt1"]); x0 = trip(g, P[n], v0, d0, hy) if v0 < 1.2 else None; new = (v0, d0); hb = ""
        if n == "R2_Badajoz4a": new = None                                     # its timer starts before r 76.2: set from the stage-B record
        elif x0 is None or abs(x0 - t0[n]) > .1:
            if n in PUB and (q := delay_only(g, P[n], t0[n], v0, hy)): new = (v0, q); hb = "published threshold, delay only"
            else:
                s = setting(g, P[n], t0[n], hy, DEL[n]) if n in DEL else setting(g, P[n], t0[n], hy); new = (round(s[2], 4), round(s[1], 2)) if s else None; hb = f"+-{400 * s[0]:.1f} kV" if s else ""
        else: hb = "kept"
        l = f"{n:14s} {t0[n]:.3f} | {v0:.4f} / {d0:.2f} s -> " + (f"{x0:.2f}" if x0 else " no  ") + " | " + (f"{new[0]:.4f} / {new[1]:.2f} s ({hb})" if new else "from the stage-B record")
        if new: rv.append(f"{Z[n]['Sbase']:g}:{new[0]:.4f}"); rt.append(f"{Z[n]['Sbase']:g}:{new[1]:.2f}")
        if A.test:
            w = g <= t0[n]; er = 400 * (P[n] - vt_[n]); e.append(er[w][-1]); f = lambda q: "-" if q is None else f"{q - t0[n]:+.2f}"; tr = trip(g, vt_[n], *new, hy) if new else None
            if new: et.append((tr or 99) - t0[n])
            l += f" | {er[w][-1]:+5.1f} {np.sqrt(np.mean(er[w] ** 2)):4.1f} | " + f(trip(g, vt_[n], v0, d0, hy) if v0 < 1.2 else None) + ", " + f(tr)
        print(l)
    print("rvt=" + ",".join(rv) + " rtt=" + ",".join(rt))
    if A.test: print(f"voltage at the trip: mean {np.mean(e):+.1f}, rms {np.sqrt(np.mean(np.square(e))):.1f} kV; trips within 0.2 s: {sum(abs(x) <= .2 for x in et)} of {len(et)}")
    if A.area:
        print("\narea plant stage | threshold, delay now -> predicted trip | " + ("trip in the record" if A.test else "target -> new delay")); ea = []
        for n in [z["name"] for z in D["R"] if z["name"].startswith("A")]:
            for s in (2, 3):
                if A.test: Z[n] = {z["name"]: z for z in T["R"]}[n]            # the settings of the tested run
                vt, td = float(Z[n][f"Vt{s}"]), float(Z[n][f"Tt{s}"]); v = lag(P[n], A.vmf) if A.vmf else P[n] - RIP[s]; x = trip(g, v, vt, td, s == 3); f = lambda q: "no" if q is None else f"{q:.2f}"
                if A.test:
                    q = {z["name"]: z for z in T["R"]}[n]; h = q["sh"] / max(q["sh"][0], 1e-6); k = [i for i in np.flatnonzero(np.diff(h) < -.01) if abs(h[i] - h[i + 1] - float(Z[n][f"Share{s}"])) < .06 or h[i] - h[i + 1] > .7]; y = float(T["g"][k[0]]) if k and T["g"][k[0]] < 81.2 else None
                    if x or y: ea.append(abs((x or 81.2) - (y or 81.2))); print(f"{n:12s} {s} | {vt:.4f}, {td:.2f} -> {f(x)} | {f(y)}")
                elif (n, s) in AREA or x: t = AREA.get((n, s)); d = delay_only(g, v, t, vt, s == 3) if t else None; print(f"{n:12s} {s} | {vt:.4f}, {td:.2f} -> {f(x)} | " + (f"{t:.2f} -> " + (f"{d:.2f} s" if d else "not above the threshold at that time") if t else "should not trip before 81.2: longer delay"))
        if A.test: print(f"area stages within 0.2 s: {sum(e <= .2 for e in ea)} of {len(ea)}, largest error {max(ea):.2f} s")
