"""K check of the v112 prevention-measure chains (paper session and owner's rule, 2026-12-30): measures are not judged by the match to the event.
Stops: any trip or breaker opening in the K run; machine frequency spread above 40 mHz for more than 3 s after r 15; a built case that differs
from v112k in anything but its list (v112_case_allow/<name>.txt); and, for p7 and p3f only (they should hardly change the state before the event),
a difference from v112kb1 of more than 2 kV in mean Carmona or 150 MW in mean exchange over r 45-54.5. For the others these two are logged.
usage: python measure_kcheck.py <code>   (called by night_check.py --k v112<code>kb1)      (agent claude-main)"""
import os, re, subprocess, sys
import numpy as np
import night_common as n
from legacy_out import load
import spread_watch
STRICT = ("p7", "p3f")
def volts(code):
    from pmu import pmu
    out = []
    for rec in (f"v112{code}kb1", "v112kb1"):
        t, c = load(f"{n.W}/v2_runs/{rec}", "v2"); r = np.asarray(t) - 12; p = pmu(t, *(c[f"V_CAR[{k}]"] for k in (1, 2, 3)), cycles=3)
        m = (p["t"] - 12 >= 45) & (p["t"] - 12 <= 54.5); out.append((float(np.nanmean(p["V"][m])), float(np.asarray(c["PFR"], float)[:len(r)][(r >= 45) & (r <= 54.5)].mean())))
    return out[0][0] - out[1][0], out[0][1] - out[1][1]
def run(code):
    k, stop = f"v112{code}kb1", []
    r = subprocess.run([sys.executable, n.HERE + "/chain_check.py", "--run", k, "--ref", "v112kb1", "--case", f"v112{code}k", "--ref-case", "v112k"], capture_output=True, text=True)
    print(r.stdout, r.stderr[-1500:])
    m = re.search(r"trips / switchings: (\d+) in the run", r.stdout)
    if "chain_check:" not in r.stdout or not m: stop.append("chain_check did not run")
    elif int(m[1]): stop.append(f"{m[1]} trip(s) or switching(s) before r 55")
    d = subprocess.run([sys.executable, n.HERE + "/case_diff.py", f"{n.W}/v112k", f"{n.W}/v112{code}k", "--allow", f"@v112_case_allow/v112{code}k.txt"], capture_output=True, text=True)
    print("\n".join(l for l in d.stdout.splitlines() if l.startswith(("differences", "case_diff"))))
    if d.returncode: stop.append("built case differs from v112k outside its list " + d.stderr[-200:])
    log = f"{n.W}/v2_runs/{k}/run.log"
    hit, top = spread_watch.check(log) if os.path.exists(log) else (None, None)
    print(f"machine frequency spread after r 15: max {top} mHz")
    if top is None: stop.append("no run.log for the spread rule")
    elif hit is not None: stop.append(f"spread above 40 mHz for more than 3 s at t {hit}")
    dv, dp = volts(code)
    if not (np.isfinite(dv) and np.isfinite(dp)): stop.append("Carmona or exchange could not be read")
    print(f"against v112kb1, mean r 45-54.5: Carmona {dv:+.2f} kV, exchange {dp:+.0f} MW" + (" (limits 2 kV, 150 MW)" if code in STRICT else " (logged only)"))
    if code in STRICT and (abs(dv) > 2 or abs(dp) > 150): stop.append(f"Carmona {dv:+.2f} kV, exchange {dp:+.0f} MW against v112kb1")
    n.compact()
    print("night_check (measure rules):", "PASS" if not stop else "STOP: " + "; ".join(stop))
    return 1 if stop else 0
if __name__ == "__main__": sys.exit(run(sys.argv[1]))
