r"""Checks every finished Part II run before its result is used (owner, 2026-12-25). Reads kept files only, changes nothing.

usage: python -X utf8 iberia_eq/pscad/mitigation/part2/part2_check.py [--runs v2_runs] [--work <run root>] [--only P5A_1p1 ...]   (exit 1 if a run fails)
 1. case:   the built .pscx differs from the no-measure run of the same base (A0 / B0 / D0) only in the measure's own parameters, and
            these have the size of the run (thresholds at least the size; reactive power adds up to the size)
 2. relays: no named plant trips while its own voltage is below its own thresholds; none stays above its threshold longer than its delay
 3. effect: when the run first differs from the no-measure run (Carmona, 0.5 kV); "none before the split" = the measure did nothing
 5. P2 measures: 8-35 Hz amplitude of the Carmona phasor below 5 kV before the split (else an oscillation, not a limit)
 4. record: reaches the end or was stopped after a collapse, no invalid numbers
"""
import argparse, concurrent.futures as cf, glob, json, os, re, sys, xml.etree.ElementTree as ET
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "..")); from legacy_out import load; from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("--work", default=os.environ.get("PSCAD_RUNROOT", r"C:\PSCAD_work\claude-main")); ap.add_argument("--runs"); ap.add_argument("--only", nargs="*"); A = ap.parse_args()
RUNS = A.runs or os.path.join(A.work, "v2_runs"); PRE = "v68lim"
OWN = {"P5": r"Vt[123]$", "P2": r"(AR|AV1|AV2)$", "P6a": r"(HQ|HV1|HV2)$", "P6b": r"(PH|PX|PF1|PF2|PV|PFQ)$", "P2Bd": r"(DT|DR|DSW|DV_\w+)$", "P4b": r"(SQ|SV1|SV2)$", "P5c": r"Tt[123]$", "P5ArK": r"(Vt[123]|Kiq)$", "P5BK": r"(Vt[123]|Kiq)$", "A0K": r"Kiq$", "B0K": r"Kiq$"}
FORCED = [b for b, x in json.load(open(os.path.join(HERE, "part2_runs.json"), encoding="utf-8"))["bases"].items() if "rforce" in x.get("keys", {})]      # Badajoz 4a trips at the report time
SUM = {"P2": "AR", "P6a": "HQ", "P4b": "SQ"}
def params(run):
    o = {}
    for d in ET.parse(os.path.join(A.work, PRE + run, "v2.pscx")).getroot().iter("Definition"):
        for u in d.iter("User"):
            for x in u.iter("param"): o[(d.get("name"), u.get("id"), (u.get("defn") or u.get("name") or "").split(":")[-1], x.get("name"))] = x.get("value")
    return o
num = lambda v: float(re.match(r"\s*([-+.\deE]+)", v or "nan").group(1))
def plants(run, c):
    bf = os.path.join(A.work, PRE + run, "v2.gf81_x86"); mp = open(os.path.join(bf, "v2.map"), encoding="latin-1").read()
    fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read())
    cl = [[v.strip() for v in a.split(",")] for a in re.findall(r"CALL RES_PlantDyn\((.*?)\)\s*\n", fs, flags=re.S)]
    od = [x for _, x in sorted((int(p), x) for p, x in re.findall(r'PGB\((\d+)\)[^\n]*Path="Main.0..(RES_Plant.\d+.):TRIP"', mp))]
    return [(v[2][2:], ch, [float(v[k]) for k in (14, 15, 16, 17, 18, 19)], float(v[20]), float(v[28])) for ch, v in zip(od, cl)]
def car(t, c): p = pmu(t, *(c[f"V_CAR[{k}]"] for k in (1, 2, 3)), cycles=3); return p["t"] - 12, p["V"]
def check(a):
    run, base = a; bad, info = [], []; sid = run.split("_")[0]; size = float(run.split("_", 1)[1].replace("p", ".").replace("m", "-")); fam = next((k for k in sorted(OWN, key=len, reverse=True) if sid.startswith(k)), "")
    t, c = load(os.path.join(RUNS, PRE + run + "c"), "v2"); r = t - 12
    trips = {k[2:]: float(r[np.argmax(c[k] > .5)]) for k in c if k.startswith("T_R") and (c[k] > .5).any() and r[np.argmax(c[k] > .5)] > 76.01}
    if not fam and run != base: bad.append("no rule for this measure yet: add its parameters to OWN")
    if fam:                                                                             # 1 case
        a1, b1 = params(run), params(base); df = [(k, b1.get(k), a1.get(k)) for k in sorted(set(a1) | set(b1), key=str) if a1.get(k) != b1.get(k) and k[3] not in ("Name", "description", "Desc")]
        mine = [x for x in df if re.search(OWN[fam], x[0][3])]; other = [x for x in df if x not in mine]
        if not mine: bad.append("the measure is not in the built case")
        if other: bad.append(f"{len(other)} other differences: " + "; ".join(f"{k[2]}.{k[3]} {o}->{n}"[:70] for k, o, n in other[:3]))
        if fam in SUM:
            s = sum(num(n) for k, o, n in mine if k[3] == SUM[fam] and n); (info if abs(s - size) <= 0.01 * size else bad).append(f"rating in the case {s:.0f} of {size:g}")
        if fam == "P5":
            low = [k for k, o, n in mine if num(n) < size - 6e-5]; info.append(f"{len(mine)} thresholds changed"); low and bad.append(f"{len(low)} changed thresholds below the size")
    for nm, ch, s, ns, trel in plants(run, c):                                              # 2 relays
        if not nm.startswith("R") or nm.startswith("R1_"): continue
        if fam == "P5" and min(s[0], s[2], s[4]) < size - 6e-5 and not sid.startswith("P5a") and not (base[0] in FORCED and nm.startswith("R2_")): bad.append(f"{nm}: threshold {min(s[0], s[2], s[4]):.4f} below the size")
        v = np.asarray(c[ch + ":VDF"], float); d = np.diff(r, prepend=r[0]); y = v.copy(); tr = trips.get(nm); hold = 0.0
        for k in range(1, len(v)): y[k] = y[k - 1] + (v[k] - y[k - 1]) * min(1.0, d[k] / max(trel, 1e-3))
        pre = r < (tr if tr else 1e9); forced = nm.startswith("R2_") and base[0] in FORCED
        if tr and not forced and y[pre].max() < s[0] - 5e-4 and v[pre].max() < min(s[2], s[4]): bad.append(f"{nm} trips at {tr:.2f} but its voltage never passed {s[0]:.4f} (highest {y[pre].max():.4f})")
        if not tr and "BRKFR" in c and not (c["BRKFR"] > .5).any():
            on = 0.0; mx = 0.0
            for k in range(1, len(y)): on = on + d[k] if y[k] > s[0] + 1e-3 else 0.0; mx = max(mx, on)
            if mx > s[1] + 0.2 and ns < 2: bad.append(f"{nm} is above {s[0]:.4f} for {mx:.2f} s (delay {s[1]:.2f} s) without a trip")
    x, v = car(t, c)                                                                      # 3 effect
    sep = float(r[np.argmax(c["BRKFR"] > .5)]) if (c["BRKFR"] > .5).any() else None
    if fam:
        tb, cb = load(os.path.join(RUNS, PRE + base + "c"), "v2"); xb, vb = car(tb, cb); e = min(x[-1], xb[-1]) - .1; m = (x > 76.1) & (x < e); q = np.flatnonzero(np.abs(v[m] - np.interp(x[m], xb, vb)) > 0.5)
        f = float(x[m][q[0]]) if len(q) else None; sb = float((tb - 12)[np.argmax(cb["BRKFR"] > .5)])
        info.append(f"differs from {base[:2]} from r {f:.2f}" if f and f < sb else "NO EFFECT before the split")
    if fam.startswith("P2"):                                                          # 5 control oscillation (paper session 2026-12-25): 8-35 Hz at Carmona < 5 kV before the split
        p_ = pmu(t, *(c[f"V_CAR[{k}]"] for k in (1, 2, 3)), cycles=1, rate=200); xr = p_["t"] - 12; vv = p_["V"]; w = (xr > 76.1) & (xr < (sep if sep else xr[-1]) - 0.05)
        amp, at = 0.0, None; dt_ = xr[1] - xr[0]; n_ = int(round(0.5 / dt_))        # tone amplitude in sliding 0.5 s windows (0.5 s steps), Hann-corrected, largest 8-35 Hz bin
        for i0 in range(int(np.flatnonzero(w)[0]) if w.any() else 0, (int(np.flatnonzero(w)[-1]) if w.any() else 0) - n_ + 1, n_):
            y_ = vv[i0:i0 + n_] - vv[i0:i0 + n_].mean(); F = np.fft.rfftfreq(n_, dt_); A_ = 2 * np.abs(np.fft.rfft(y_ * np.hanning(n_))) / (n_ / 2); b_ = (F >= 8) & (F <= 35)
            if A_[b_].max() > amp: amp, at = float(A_[b_].max()), float(xr[i0 + n_ // 2])
        info.append(f"8-35 Hz at Carmona {amp:.1f} kV (r {at or 0:.1f})"); amp >= 5 and bad.append(f"control oscillation: 8-35 Hz at Carmona {amp:.1f} kV (>= 5) before the split: not a limit")
    if not all(np.isfinite(c[k]).all() for k in ("BRKFR", "V_CAR[1]", "PFR")): bad.append("invalid numbers in the record")      # 4 record
    if r[-1] < 99.5 and sep is None: bad.append(f"ends at r {r[-1]:.1f} without a collapse")
    return run, bad, info
if __name__ == "__main__":
    runs = sorted(os.path.basename(os.path.dirname(f))[len(PRE):-1] for f in glob.glob(os.path.join(RUNS, PRE + "*c", "v2.npz"))); runs = [x for x in runs if not A.only or x in A.only]; J, n = [], 0
    for x in runs:
        cfg = json.load(open(os.path.join(HERE, "part2_runs.json"), encoding="utf-8")); b = next((q["base"] for q in cfg["searches"] if q["id"] == x.split("_")[0]), None); J.append((x, f"{b}0_0"))
    with cf.ProcessPoolExecutor(4) as ex:
        F = {ex.submit(check, j): j[0] for j in J}
        for f in F:
            try: run, bad, info = f.result()
            except Exception as e: run, bad, info = F[f], [f"check failed: {type(e).__name__} {e}"], []
            n += bool(bad); print(f"{'FAIL' if bad else 'ok  '} {run:14s} " + " | ".join(bad + info), flush=True)
    print(f"{len(J) - n} of {len(J)} runs pass"); sys.exit(1 if n else 0)
