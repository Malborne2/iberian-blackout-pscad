r"""Outcome rule for Part II runs (owner, 2026-12-25): is a run without a separation "prevented" or "not settled" at its end?

usage: python iberia_eq/pscad/mitigation/part2/settled_check.py <record> [<record> ...] [--at R] [--par 3]
  PSCAD_RUNS = folder with the records; PSCAD_CASES = folder with the case folders (default: the parent of PSCAD_RUNS).
prevented = all of:  1. no plant trip in the last 15 s (separation from France is judged by the driver before this check);
  2. Iberian frequency stays above 49.8 Hz (first defence step, pumps) when the trend of the last 10 s is extended 30 s ahead;
  3. no connected RES plant reaches its lowest overvoltage threshold (VDF against min Vt1..Vt3) in the same projection; only rising voltages are extended.
Trend = mean over 2 s at the end minus the same mean 10 s earlier. 15 s = about twice the longest relay delay (6.77 s); 30 s = the extension r 100 to 130:
both are our own choices. Exit code 0 if every record is prevented, 1 if any is not settled, 2 on an error. Plants are matched by Sbase and call order.
"""
import argparse, os, re, sys
import xml.etree.ElementTree as ET
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
QUIET, BACK, AHEAD, FMIN = 15.0, 10.0, 30.0, 49.8
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"); CASES = os.environ.get("PSCAD_CASES", os.path.dirname(os.path.normpath(RUNS)))

def thresholds(case):
    """[(map name, Sbase, lowest threshold)] of the RES plants of a built case."""
    b = os.path.join(case, "v2.gf81_x86"); names = list(dict.fromkeys(re.findall(r"(RES_Plant\(\d+\)):", open(os.path.join(b, "v2.map"), encoding="latin-1").read())))
    f = re.sub(r"&\s*\n\s*&", "", open(os.path.join(b, "Main.f"), encoding="latin-1").read())
    sb = [float(v.split(",")[3]) for v in re.findall(r"CALL RES_PlantDyn\((.*?)\)\s*\n", f, flags=re.S)]
    m = [x for x in ET.parse(os.path.join(case, "v2.pscx")).getroot().iter("Definition") if x.get("name") == "Main"][0].find("schematic"); vt = {}
    for u in m.findall("User"):
        if u.get("defn") == "v2:RES_Plant":
            p = {q.get("name"): q.get("value") for q in u.iter("param")}; vt[round(float(p["Sbase"]), 2)] = min(float(p[f"Vt{i}"]) for i in (1, 2, 3))
    if not names or len(names) != len(sb) or len(vt) != len(sb): raise ValueError(f"plants do not match: {len(names)} names, {len(sb)} calls, {len(vt)} thresholds")
    return [(n, s, vt[round(s, 2)]) for n, s in zip(names, sb)]

def check(rec, at=None):
    import numpy as np
    from legacy_out import load
    try:
        t, c = load(os.path.join(RUNS, rec), "v2"); r = t - 12.0; end = min(at or 1e9, float(r[-1]) - 0.05)
        m = lambda y, a: float(np.mean(y[(r > a - 2) & (r <= a)])); why = []
        F = np.median([c[k] for k in c if k.endswith(":Wspd")], axis=0) / (2 * np.pi)
        trips = [float(r[np.argmax(c[k] > 0.5)]) for k in c if k.startswith("T_R") and (c[k] > 0.5).any()]
        for k in c:                                              # S36 sec 89 (paper): partial trips of the zone aggregates (RES_Plant(n):STGSH drops by > 0.02) count too
            if k.endswith(":STGSH"):
                y = np.asarray(c[k])[10:]; dn = np.flatnonzero(np.diff(y) < 0)   # skip the first samples (a restart steps the shares at its first sample)
                if len(dn):                                       # every step down; a trip time where the cumulative drop since the step before passes 0.02
                    y0 = y[0]
                    for i in dn:
                        if y0 - y[i + 1] > 0.02: trips.append(float(r[i + 11])); y0 = y[i + 1]
        last = max([x for x in trips if x <= end], default=0.0)
        if end - last < QUIET: why.append(f"trip at r {last:.2f}")
        f1 = m(F, end); fp = f1 + (f1 - m(F, end - BACK)) / BACK * AHEAD
        if fp < FMIN: why.append(f"frequency would reach {fp:.2f} Hz")
        mar = []
        for n, s, v in thresholds(os.path.join(CASES, (rec[:-2] if rec.endswith("cr") else rec[:-1] if rec.endswith("c") else rec))):
            if (c[n + ":TRIP"][r <= end] > 0.5).any(): continue
            b = m(c[n + ":VDF"], end); mar.append((v - b - max(0.0, b - m(c[n + ":VDF"], end - BACK)) / BACK * AHEAD, s, v, b))
        lo = min(mar)
        if lo[0] <= 0: why.append(f"plant {lo[1]:g} MVA would reach {lo[2]:.4f} pu (now {lo[3]:.4f})")
        return rec, "not settled" if why else "prevented", f"r {end:.1f}, last trip {last:.2f}, f {f1:.3f} -> {fp:.3f} Hz, margin {400 * lo[0]:+.1f} kV" + (": " + "; ".join(why) if why else "")
    except Exception as x: return rec, "error", repr(x)[:160]

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("records", nargs="+"); ap.add_argument("--at", type=float); ap.add_argument("--par", type=int, default=3); a = ap.parse_args()
    with ProcessPoolExecutor(a.par) as e: R = list(e.map(check, a.records, [a.at] * len(a.records)))
    for x in R: print(f"{x[0]:24s} {x[1]:12s} {x[2]}")
    sys.exit(2 if any(x[1] == "error" for x in R) else int(any(x[1] != "prevented" for x in R)))
