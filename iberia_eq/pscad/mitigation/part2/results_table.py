r"""Write PART2_RESULTS.md: every valid Part II run, scored again from its raw record (not copied from results.csv).

usage: python iberia_eq/pscad/mitigation/part2/results_table.py [--par 4] [--max-new 200]
  PSCAD_RUNS / PSCAD_CASES as in settled_check.py. Scores are cached in results_table.json by record; a new or changed record is scored again.
Valid = slow reactive control frozen from r 76 (K and L searches, Q-frozen chains), or a collapse before that control matters (see NOTES).
Outcome: collapsed = Iberia loses step or the France breaker opens; else the rule of settled_check.py. To add runs, extend RUNS.
"""
import argparse, json, os, re, sys, time
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..", "..")]
import settled_check as s
CACHE, OUT = os.path.join(HERE, "results_table.json"), os.path.join(HERE, "PART2_RESULTS.md")
L = "v68lim{}c".format
lim = lambda se, *z: [(L(f"{se}_{str(x).replace('.', 'p')}"), x) for x in z]
# (code, what, unit, base, [(record, size)])
RUNS = [
 ("REF", "No measure, own relays", "", "A", lim("A0K", 0)), ("REF", "No measure, 4a forced", "", "B", lim("B0K", 0)), ("REF", "No measure, long chain, 4a forced", "", "D", lim("D0K", 0)),
 ("GFM", "Grid-forming, western Andalusia only", "% of plants", "D", [("v78gkS08g2DLcr", 8)]), ("P1", "Voltage control, share of plants", "% of plants", "D", [("v78pkS15g2DLcr", 15), ("v78pkS24g2DLcr", 24), ("v78pkS52g2Dc", 52), ("v78pkg2DLcr", 100)]), ("P1", "Voltage control, grid code: 2 % slope, 1 s response", "% of plants", "D", [("v78pcS24g2DLcr", 24)]), ("P1", "Voltage control, P.O. 7.4 (June 2026): 3.3 % slope, 20 s response", "% of plants", "D", [("v78poS24g2DLcr", 24)]), ("P1", "Voltage control, only outside the south", "% of plants", "D", [("v78pkN34g2Dc", 34)]), ("P1", "Voltage control, nothing forced", "% of plants", "unforced", [("v78pkgUDLcr", 100)]),
 ("GFM", "Grid-forming, share of plants", "% of plants", "D", [("v78gkS07g2DLcr", 7), ("v78gkS15g2DLcr", 15), ("v78gkS24g2DLcr", 24), ("v78gkS52g2Dc", 52), ("v78gkg2DLcr", 100)]), ("GFM", "Grid-forming, only outside the south", "% of plants", "D", [("v78gkN34g2Dc", 34)]), ("GFM", "Grid-forming, nothing forced", "% of plants", "unforced", [("v78gkS15UDLcr", 15), ("v78gkgUDLcr", 100)]),
 ("P2", "Reactors following the voltage, own relays", "Mvar", "A", lim("P2AK", 2000) + lim("P2AKL", 2500, 3000)), ("P2", "Reactors following the voltage, 4a forced", "Mvar", "B", lim("P2BL", 2500, 3000, 4000)),
 ("P2r", "One reactor at Granada from r 55.5, nothing forced", "Mvar", "A", [("v68limP2r_1Lcr", 150)]), ("P2r", "One reactor at Granada from r 60, after the Granada trip, nothing forced", "Mvar", "A", [("v68limP2rL_1Lcr", 150)]),
 ("P2d", "Reactors, all zones, after 0.05 s", "Mvar", "D", lim("P2Bd005K", 1000, 1250) + [("c130P2Bd005K_1500cr", 1500)] + lim("P2Bd005K", 2000, 4000)),
 ("P2d", "Reactors, all zones, after 1 s", "Mvar", "D", lim("P2Bd1K", 1000) + [("c130P2Bd1K_1750cr", 1750)] + lim("P2Bd1KL", 2125) + [("c130P2Bd1K_2500cr", 2500)] + lim("P2Bd1K", 2875, 3250) + lim("P2Bd1KL", 4000)),
 ("P2d", "Reactors, all zones, after 2 s", "Mvar", "D", lim("P2Bd2KL", 4000)), ("P2d", "Reactors, all zones, after 3 s", "Mvar", "D", lim("P2Bd3K", 4000)),
 ("P2s", "Reactors, south incl. southern Portugal, after 1 s", "Mvar", "D", [("c130P2sBd1K_1000cr", 1000)] + lim("P2sBd1K", 1250, 1500, 2000, 4000)),
 ("P3", "Synchronous units absorb more", "", "D", [("v76p3kgDc", "")]), ("P3F", "Synchronous units hold voltage more tightly", "", "D", [("v76p3FkgDc", "")]), ("P4b", "STATCOM", "Mvar", "B", lim("P4bB", 1000) + lim("P4bBL", 2000, 2500, 3000, 4000)),
 ("P4", "Synchronous condensers, six official sites", "MVA", "D", [("v76p4hkgDLcr", 1000), ("v76p4nkgDLcr", 2000)]), ("P4e", "Planned e-STATCOMs, Granada and 4a forced", "Mvar", "D", [("v76p4ekgDLcr", 600)]), ("P4e", "Planned e-STATCOMs, nothing forced", "Mvar", "unforced", [("v76p4ekUDLcr", 600)]),
 ("P5", "Higher trip thresholds, own relays", "pu", "A", lim("P5ArKa", 1.08125, 1.085) + [("c130P5ArKa_1p08312c", 1.08312)]), ("P5", "Higher trip thresholds, 4a forced", "pu", "B", lim("P5BK", 1.10125, 1.11312, 1.11906, 1.12203) + lim("P5BKL", 1.125)),
 ("P5a", "Higher threshold, Badajoz 4a only", "pu", "A", lim("P5aArK", 1.12)), ("P5c", "Longer trip delay", "s", "B", lim("P5cB", 2, 3, 5)),
 ("P6a", "HVDC links absorb reactive power", "Mvar", "D", lim("P6aT", 1200)), ("P6b", "HVDC links reverse power", "MW", "D", lim("P6bT", 1000)),
 ("P7", "Inertia of the Iberian units", "", "D", [("v79hkgDc", "+20 %")]), ("P8", "Small PV rides through", "", "D", [("v76p8kgDc", "")]),
 ("P10", "Lower starting voltage", "Mvar", "D", [("v76p10s600kgDc", 600), ("v76p10s1200kgDLcr", 1200), ("v76p10kgDc", 2000)]), ("C1", "No load shedding", "", "B", lim("C1B", 1)), ("C2", "Load shedding exactly as planned", "", "B", lim("C2B", 1)),
]
# First versions of runs above that were repeated or continued to r 130: they count as tests on the dashboard, the longer run decides.
FIRST = [("GFM", "western Andalusia only", "% of plants", "D", [("v78gkS08g2Dc", 8)]), ("P1", "grid code: 2 % slope, 1 s response", "% of plants", "D", [("v78pcS24g2Dc", 24)]), ("P1", "P.O. 7.4 (June 2026): 3.3 % slope, 20 s response", "% of plants", "D", [("v78poS24g2Dc", 24)]), ("P4", "six official sites", "MVA", "D", [("v76p4hkgDc", 1000)]), ("P4e", "Granada and 4a forced", "Mvar", "D", [("v76p4ekgDc", 600)]), ("P4e", "nothing forced", "Mvar", "unforced", [("v76p4ekUDc", 600)]), ("GFM", "share of plants", "% of plants", "D", [("v78gkS07g2Dc", 7)]), ("P2r", "at Granada from r 60, nothing forced", "Mvar", "A", [("v68limP2rL_1c", 150)]), ("GFM", "nothing forced", "% of plants", "unforced", [("v78gkS15UDc", 15)]), ("P10", "Lower starting voltage", "Mvar", "D", [("v76p10s1200kgDc", 1200)]), ("P1", "share of plants", "% of plants", "D", [("v78pkS15g2Dc", 15)]), ("P2r", "at Granada, nothing forced", "Mvar", "A", [("v68limP2r_1c", 150)]), ("GFM", "share of plants", "% of plants", "D", [("v78gkS15g2Dc", 15)]), ("P1", "share of plants", "% of plants", "D", [("v78pkS24g2Dc", 24)]), ("P4", "six official sites", "MVA", "D", [("v76p4nkgDc", 2000)]), ("P5", "Higher trip thresholds, own relays", "pu", "A", lim("P5ArKa", 1.08312)), ("GFM", "share of plants", "% of plants", "D", [("v78gkS24g2Dc", 24)]), ("P1", "nothing forced", "% of plants", "unforced", [("v78pkgUDc", 100)]), ("GFM", "nothing forced", "% of plants", "unforced", [("v78gkgUDc", 100)]), ("P1", "all plants", "% of plants", "D", [("v78pkg2Dc", 100)]), ("GFM", "all plants", "% of plants", "D", [("v78gkg2Dc", 100)]), ("P2", "own relays", "Mvar", "A", lim("P2AK", 3000, 4500)), ("P2", "4a forced", "Mvar", "B", lim("P2BK", 4000)), ("P2d", "all zones, after 0.05 s", "Mvar", "D", lim("P2Bd005K", 1500)), ("P2d", "all zones, after 1 s", "Mvar", "D", lim("P2Bd1K", 1750, 2500, 4000)),
 ("P2d", "all zones, after 2 s", "Mvar", "D", lim("P2Bd2K", 4000)), ("P2s", "south, after 1 s", "Mvar", "D", lim("P2sBd1K", 1000)), ("P4b", "STATCOM", "Mvar", "B", lim("P4bB", 2000, 4000)),
 ("P5", "4a forced", "pu", "B", lim("P5BK", 1.125))]
NOTES = """- **Bases.** A: every relay acts on its own. B: Badajoz 4a trip forced at r 76.44. D: long chain, Granada and 4a forced; P1, GFM, P3, P4, P7, P8 and P10 are in the model from r 0, P2d, P2s and P6 act after 4a. Unforced: long chain, no trip forced.
- **r** = seconds after 12:32:00. The runs start from the snapshot at r 76, so only trips after r 76.4 are counted; Granada (r 57) comes before it.
- P5c 5 s, P4b 1,000 and the control case C1 were run without the frozen slow control; they collapse, and that control only matters in long runs without a collapse.
- P10 2,000 Mvar lowered the voltage by about 35 kV, 600 Mvar by 8 to 9 kV in the south (r 75-76). P2s 1,000 and the c130 runs continue a 100 s run from its snapshot.
- Runs with a fault in the test (HVDC first tests, first GFM and P1, P2s and P2d without damping) are left out; they are marked INVALID in results.csv and RUNLOG."""
_th = s.thresholds
def thresholds(case):
    b = os.path.basename(case); b = b[:-2] if b.endswith("cr") else b
    for n in (b, b.replace("c130", "v68lim")):
        p = os.path.join(s.CASES, n)
        if os.path.exists(os.path.join(p, "v2.pscx")): return _th(p)
    raise FileNotFoundError(case)
s.thresholds = thresholds

def score(rec):
    import numpy as np
    from legacy_out import load
    t, c = load(os.path.join(s.RUNS, rec), "v2"); r = t - 12.0; o = {"r0": round(float(r[0]), 1), "r_end": round(float(r[-1]), 1)}
    for k in ("OOS", "BRKFR"):
        i = np.flatnonzero(np.abs(c[k] - c[k][5]) > 0.5); o[k] = round(float(r[i[0]]), 2) if len(i) else None
    sep = [x for x in (o["OOS"], o["BRKFR"]) if x]; stop = o["BRKFR"] or 1e9
    tr = sorted((round(float(r[np.argmax(c[k] > 0.5)]), 2), re.sub(r"^T_R\d+_?", "", k)) for k in c if k.startswith("T_R") and (c[k] > 0.5).any()); o["trips"] = [x for x in tr if 76.4 < x[0] <= stop]
    if sep: o.update(outcome="collapsed", detail="")
    else: _, o["outcome"], o["detail"] = s.check(rec)
    return rec, o

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--par", type=int, default=4); ap.add_argument("--max-new", type=int, default=200); a = ap.parse_args()
    C = json.load(open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
    def mt(n):                                                  # finished = full run with copied outputs, or a stopped (collapsed) run saved as v2.npz
        d = os.path.join(s.RUNS, n); g, z = os.path.join(d, "run.log"), os.path.join(d, "v2.npz")
        if os.path.exists(z): return int(os.path.getmtime(z))
        return int(os.path.getmtime(g)) if os.path.exists(g) and "outputs copied" in open(g, encoding="utf-8", errors="replace").read()[-3000:] else None
    par = lambda n: re.sub("Lcr$", "c", n) if n.endswith("Lcr") else n[:-1].replace("c130", "v68lim")   # <x>cr continues from r 100: earlier trips come from the first record
    M = {n: mt(n) for *_, z in RUNS + FIRST for k, _ in z for n in ([k, par(k)] if k.endswith('cr') else [k])}; todo = [n for n, m in M.items() if m and (C.get(n, {}).get("mtime") != m or C[n]["outcome"] == "error")][:a.max_new]
    with ProcessPoolExecutor(a.par) as e:
        for n, o in e.map(score, todo): C[n] = {**o, "mtime": M[n]}
    json.dump(C, open(CACHE, "w", encoding="utf-8", newline="\n"), indent=0, sort_keys=True)
    W = ["# Part II results, scored from the raw records", "", f"Generated {time.strftime('%Y-%m-%d %H:%M')} by `results_table.py`; do not edit by hand. Outcome rule: `settled_check.py`.", "", NOTES, "",
         "| Code | Measure | Size | Base | Outcome | Run to r | Trips from 4a on | Last trip r | Loses step r | France opens r | Margin kV | Frequency Hz, now -> projected | Record |", "|" + "---|" * 13]
    miss, H, rows = [], W[-2:], []
    for title, RR in (("", RUNS), ("## First versions to r 100, repeated or continued later", FIRST)):
        if title: W += ["", title, ""] + H
        n0 = len(W)
        for code, what, unit, base, z in RR:
            for n, x in z:
                o = C.get(n)
                if not o: miss.append(n); continue
                m = re.search(r"f ([\d.]+ -> [\d.]+) Hz, margin ([+-][\d.]+)", o["detail"]); T = o["trips"]; T = [x for x in C[par(n)]["trips"] if x[0] < o["r0"]] + [x for x in T if x[0] > o["r0"] + 0.1] if n.endswith("cr") else T; f = lambda v: "-" if v is None else v
                W.append(f"| {code} | {what} | {x} {unit if x != '' else ''} | {base} | {o['outcome']} | {o['r_end']} | {len(T)} | {T[-1][0] if T else '-'} | {f(o['OOS'])} | {f(o['BRKFR'])} | {m[2] if m else '-'} | {m[1] if m else '-'} | {n} |")
        rows.append(len(W) - n0)
    ref = sum(1 for q in RUNS if q[0] == "REF" for n, _ in q[4] if n in C)
    W += ["", f"Count: {rows[0] - ref} measure runs + {ref} reference runs in the first table, {rows[1]} first versions in the second: {rows[0] - ref + rows[1]} valid measure tests."]
    if miss: W += ["", "Not finished or not found: " + ", ".join(dict.fromkeys(miss))]
    open(OUT, "w", encoding="utf-8", newline="\n").write("\n".join(W) + "\n"); print(len(todo), "scored;", rows, "rows; missing", miss, [n for n in C if C[n]["outcome"] == "error"])
