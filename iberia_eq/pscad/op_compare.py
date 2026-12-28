"""Snapshot set-point test: the operating point of two runs over the same window (RUNLOG sec 69 limits, agent claude-paper).
usage: op_compare.py <test run> <reference run> [r1 r2]     default window r 72-75.95
Limits set before the test (sec 69): mean export within 50 MW, 400 kV voltages within 1.0 kV, frequency within 5 mHz. Swing = peak to peak in the window, reported, no limit set."""
import os, sys, numpy as np
from concurrent.futures import ThreadPoolExecutor
from legacy_out import load
B = "FR CAT CAT_S N ARA MAD NW CYL PT_N PT_S BAD CAC SE SCE WAN CAR GRA VAL".split()
def sig(rec, k):
    t, c = rec; q = np.ones(20) / 20                             # 20 ms mean, as in the other tools; F = mean speed of all synchronous units [Hz]
    if k == "PFR": v = np.asarray(c[k], float)
    elif k == "F": v = np.mean([np.asarray(c[z], float) for z in c if z.startswith("SyncUnit(") and z.endswith(":Wspd")], 0); v = v * (50 if abs(v[-1]) < 2 else 50 / (100 * np.pi) if v[-1] > 200 else 1)
    else: v = np.sqrt(sum(np.asarray(c[f"V_{k}[{i}]"], float) ** 2 for i in (1, 2, 3)))
    return np.asarray(t, float) - 12, np.convolve(v, q, "same")
def main(a, b, r1=72.0, r2=75.95):
    bad = 0; miss = []
    with ThreadPoolExecutor(2) as ex: rec = dict(zip((a, b), ex.map(lambda n: load(os.path.join(os.environ['PSCAD_RUNS'], n), 'v2'), (a, b))))
    for k in ["PFR", "F"] + B:
        o = []
        for run in (a, b):
            try: r, y = sig(rec[run], k)
            except KeyError: o = None; break
            w = (r >= r1) & (r <= r2); o.append((y[w].mean(), np.ptp(y[w]), w.sum()))
        if o is None or min(z[2] for z in o) < 10: miss.append(k); continue
        d = o[0][0] - o[1][0]; lim, s, u = (50, 1, "MW") if k == "PFR" else (5, 1000, "mHz") if k == "F" else (1.0, 1, "kV"); no = abs(d * s) > lim; bad += no
        print(f"{k:6s} test {o[0][0]:10.3f}  reference {o[1][0]:10.3f}  difference {d * s:8.2f} {u:3s} (limit {lim}) {'OVER' if no else 'ok':5s} swing {o[0][1] * s:7.1f} / {o[1][1] * s:7.1f}")
    print("not compared:", miss); print("PASS" if not bad and not miss else f"NOT PASSED: {bad} over the limit, {len(miss)} not compared")
if __name__ == "__main__": main(sys.argv[1], sys.argv[2], *map(float, sys.argv[3:5]))
