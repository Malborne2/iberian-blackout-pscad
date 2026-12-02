r"""Run sentinel (S31 sec 89): exits on the first new event in the build / pipeline logs, so a tracked background task notifies.

usage: python iberia_eq\pscad\run_sentinel.py [--max-h 4]
Watches iberia_eq\pscad\build_*.log, pipeline_*.log, watch_*.log and iberia_eq\rms\sweep\pipeline_e2.log (files changed in the
last 12 h). Lines already present at start are ignored. An event is a new line containing ' failed', ' stopped', ' done',
'FAIL', 'KILLED', 'replaced' or 'batch done'. Prints the events (after a 20 s grace for more) and exits; exits after --max-h.
"""
import argparse, glob, os, re, time
H = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument("--max-h", type=float, default=4.0); a = ap.parse_args()
EV = re.compile(r" failed| stopped| done|FAIL|KILLED|replaced|batch done")
def files():
    fs = glob.glob(os.path.join(H, "build_*.log")) + glob.glob(os.path.join(H, "pipeline_*.log")) + glob.glob(os.path.join(H, "watch_*.log"))
    fs.append(os.path.join(H, "..", "rms", "sweep", "pipeline_e2.log"))
    return [f for f in fs if os.path.exists(f) and time.time() - os.path.getmtime(f) < 12 * 3600]
seen = {f: os.path.getsize(f) for f in files()}
t0 = time.time(); hits = []
while time.time() - t0 < a.max_h * 3600:
    for f in files():
        n = os.path.getsize(f); s0 = seen.get(f, 0)
        if n > s0:
            with open(f, encoding="utf-8", errors="replace") as fh: fh.seek(s0); new = fh.read()
            seen[f] = n
            hits += [f"{os.path.basename(f)}: {ln.strip()[:200]}" for ln in new.splitlines() if EV.search(ln) and "r " not in ln[:12]]
    if hits:
        time.sleep(20); print("\n".join(hits)); break
    time.sleep(30)
else: print("sentinel: no event within", a.max_h, "h")
