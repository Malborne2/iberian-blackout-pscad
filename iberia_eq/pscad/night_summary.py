r"""Score one stage-C run against the report and append it to a CSV (S31 sec 116, unattended overnight batches).

usage: python iberia_eq\pscad\night_summary.py <run folder name> --name <spec variant> --spec <spec file> --prefix <base>b
                                               [--csv night_s116.csv]
Columns: run, spec values, f < 49.5 / 49 / 48 and BRKFR / BRKM3 times (cascade_events.py --tw 1), Iberian machine-speed RoCoF
(median of the SyncUnits within 0.3 Hz of the median at r 79.5) over r 80.0-80.3 / 80.3-80.6, f(CAT) - f(MAD) at r 81.5 / 82 / 83
(speed_split.py), score.
Score = sum of |t - report| over f < 49.5 / 49 / 48 (80.18 / 80.60 / 82.04) and France separation (81.40), 3 s for a missing
event, + 2 x max(0, max |f(CAT) - f(MAD)| over r 80.5-84 (0.25 s grid) - 0.5) (capped at 5; sec 117): lower is better. A run that did not finish gets score 99.
"""
import argparse, csv, os, re, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--name", required=True); ap.add_argument("--spec", required=True)
ap.add_argument("--prefix", required=True); ap.add_argument("--csv", default=os.path.join(HERE, "night_s116.csv")); A = ap.parse_args()
REF = {"f495": 80.18, "f490": 80.60, "f480": 82.04, "BRKFR": 81.40}
kv = [l.split("|", 1)[1].strip() for l in open(os.path.join(HERE, A.spec), encoding="utf-8") if "|" in l and not l.startswith("#") and l.split("|")[0].strip() == A.name]
row = {"run": A.run, "name": A.name, "spec": kv[0] if kv else "?", "score": 99.0}
try:
    o = subprocess.run([sys.executable, os.path.join(HERE, "cascade_events.py"), A.run, "--tw", "1", "--prefix", A.prefix], capture_output=True, text=True, timeout=900).stdout
    for key, pat in (("f495", r"f < 49.5:\s+([\d.]+)"), ("f490", r"f < 49.0:\s+([\d.]+)"), ("f480", r"f < 48.0:\s+([\d.]+)"),
                     ("BRKFR", r"([\d.]+)\s+BRKFR"), ("BRKM3", r"([\d.]+)\s+BRKM3")):
        m = re.search(pat, o); row[key] = float(m.group(1)) if m else ""
    TS = [80.5 + 0.25 * i for i in range(15)]                   # sec 117: slip over r 80.5-84 (one sample at r 82 hid pole slips)
    o = subprocess.run([sys.executable, os.path.join(HERE, "speed_split.py"), A.run, "--times"] + [f"{x:g}" for x in TS], capture_output=True, text=True, timeout=900).stdout
    m = re.search(r"f\(CAT\) - f\(MAD\) (.*?) Hz", o)
    if m:
        D = {float(a_): float(b_) for a_, b_ in re.findall(r"r ([\d.]+) ([+-][\d.]+)", m.group(1))}
        row["dcat815"], row["dcat82"], row["dcat83"] = D.get(81.5, ""), D.get(82.0, ""), D.get(83.0, "")
        row["dcatmax"] = max(abs(v) for v in D.values())
    from legacy_out import load
    t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), A.run), "v2"); r = t - 12.0
    F = np.array([c[k] for k in c if k.startswith("SyncUnit(") and k.endswith(":Wspd")]) / (2 * np.pi)
    j = np.searchsorted(r, 79.5); ib = np.abs(F[:, j] - np.median(F[:, j])) < 0.3; fm = np.median(F[ib], axis=0)
    for key, (a_, b_) in (("rocof_80_803", (80.0, 80.3)), ("rocof_803_806", (80.3, 80.6))):
        i0, i1 = np.searchsorted(r, a_), np.searchsorted(r, b_); row[key] = round(float((fm[i1] - fm[i0]) / (b_ - a_)), 3)
    if r[-1] > 84.0:
        sc = sum(abs(row[k] - v) if row.get(k) not in ("", None) else 3.0 for k, v in REF.items())
        if "dcatmax" in row: sc += min(5.0, 2 * max(0.0, row["dcatmax"] - 0.5))
        row["score"] = round(sc, 3)
except Exception as e:                                          # keep the batch going: a broken run scores 99
    row["error"] = str(e)[:200]
cols = ["run", "name", "score", "f495", "f490", "f480", "BRKFR", "BRKM3", "rocof_80_803", "rocof_803_806", "dcat815", "dcat82", "dcat83", "dcatmax", "spec", "error"]
new = not os.path.exists(A.csv)
with open(A.csv, "a", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
    if new: w.writeheader()
    w.writerow(row)
print(row)
