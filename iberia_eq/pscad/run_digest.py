r"""One line per run: report_overlay scores + key event times (token-saving status tool; RUNLOG S34c sec 106, claude-main).

usage: python iberia_eq/pscad/run_digest.py <run>[:<prefix>] ... [--ref v38gk3ec:v38g0300b,v38k3fb1]
Scores come from report_overlay --score (computed once, cached in logs_s34/digest_scores.txt); events from cascade_events.py.
Columns: e18 (Carmona r 0-78.8 mean err kV), dip (window-b RMS kV), f49.5/f49/f48 errors (s), sep err (s), exch RMS (GW),
lost excess r 79/80 (GW), Gra (Granada trip r), BRK (France tie opening r). The --ref run is printed first for comparison.
"""
import argparse, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); CACHE = os.path.join(HERE, "logs_s34", "digest_scores.txt")
ap = argparse.ArgumentParser(); ap.add_argument("runs", nargs="+"); ap.add_argument("--ref", default="v38gk3ec:v38g0300b,v38k3fb1")
A = ap.parse_args()
def cached():
    if not os.path.exists(CACHE): return {}
    return {l.split()[0]: dict(kv.split("=") for kv in l.split()[1:]) for l in open(CACHE) if l.strip()}
def score(run, prefix):
    S = cached()
    if run not in S:
        subprocess.run([sys.executable, os.path.join(HERE, "report_overlay.py"), run, "--tw", "1", "--xlim", "0", "85", "--zoom", "70",
                        "--prefix", prefix, "--score", CACHE], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        S = cached()
    return S.get(run, {})
def events(run, prefix):
    try: out = subprocess.run([sys.executable, os.path.join(HERE, "cascade_events.py"), run, "--tw", "1", "--prefix", prefix],
                              capture_output=True, text=True, timeout=600).stdout
    except Exception: return "", ""
    g = re.search(r"([\d.]+)\s+R1_Granada", out); b = re.search(r"([\d.]+)\s+BRKFR", out)
    return (g.group(1) if g else "-"), (b.group(1) if b else "-")
f = lambda d, k, s=1.0: f"{abs(float(d[k])) * s:5.2f}" if k in d and d[k] != "nan" else "  -  "
print("run          e18  dip  f49.5 f49  f48  sep  exch  l79  l80   Gra    BRK")
for item in [A.ref] + A.runs:
    run, _, prefix = item.partition(":")
    prefix = prefix or "v38g0300b,v38k3fb1"
    d = score(run, prefix); gra, brk = events(run, prefix)
    print(f"{run:11s} {f(d,'e18')} {f(d,'rb')} {f(d,'f49.5')} {f(d,'f49')} {f(d,'f48')} {f(d,'brk')} {f(d,'exr',1e-3)} "
          f"{f(d,'lg79',1e-3)} {f(d,'lg80',1e-3)} {gra:>6s} {brk:>6s}")
