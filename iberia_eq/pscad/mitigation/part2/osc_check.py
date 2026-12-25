r"""Control-oscillation warning for Part II runs (S36 sec 68, paper session): amplitude of the 5-45 Hz part of every zone voltage (line-to-line
rms magnitude of the V_<zone> three-phase channels, kV) in 0.6 s windows (half overlap) from r 76.5 to the split (or the end); a warning if three windows in a row (>= 1.2 s) are all above 3 kV.
A warning is reported with the run, never used to relabel it automatically. P2sB 4000 (20-22 Hz, up to 21 kV) is the case that led to it.
usage: python osc_check.py <record> [<record> ...] [--sep R]  |  python osc_check.py --state (all finished campaign runs)   (records in PSCAD_RUNS; --sep only with one record)
library: check(rec, sep=None) -> (max amplitude kV, zone, window start r, frequency Hz)
"""
import os, sys
import numpy as np
from scipy.signal import butter, sosfiltfilt
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); from legacy_out import load
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"); LIMIT, WIN = 3.0, 0.6

EXCL = {"BAD_TS", "GRA_TS", "WAN_TS"}                            # plant transformer stations (named plants trip there)

def early(rec, sep=None, r1=79.2):
    """S36 sec 69 (paper session): largest 5-45 Hz amplitude of any zone voltage in 0.6 s windows from r 76.5 to r 79.2 (or the split); B0K < 2 kV,
    P2sB 13 kV; warning above 5 kV."""
    t, c = load(os.path.join(RUNS, rec), "v2"); t = np.asarray(t); r = t - 12.0; dt = float(np.median(np.diff(t))); n = int(WIN / dt)
    end = min(r1, float(sep) if sep else 1e9, float(r[-1])); w = (r >= 76.5) & (r <= end)
    if w.sum() < n: return 0.0, ""
    sos = butter(4, [5.0, 45.0], btype="band", fs=1.0 / dt, output="sos"); best = (0.0, "")
    for z in sorted({k.split(":")[-1][2:-3] for k in c if k.startswith("V_") and k.endswith("[1]")} - EXCL):   # plant stations excluded: trip steps
        v = np.sqrt(sum(np.asarray(c[f"V_{z}[{i}]"], dtype=float) ** 2 for i in (1, 2, 3)) * 2 / 3) * np.sqrt(3) / np.sqrt(2)
        y = sosfiltfilt(sos, v)[w]
        for i in range(0, len(y) - n + 1, n // 2):
            a = (y[i:i + n].max() - y[i:i + n].min()) / 2
            if a > best[0]: best = (float(a), z)
    return best

def check(rec, sep=None):
    t, c = load(os.path.join(RUNS, rec), "v2"); t = np.asarray(t); r = t - 12.0; dt = float(np.median(np.diff(t)))
    end = min(float(sep) if sep else 1e9, float(r[-1])) - 0.05; n = int(WIN / dt); h = n // 2
    w = (r >= 76.5) & (r <= end)                                 # sec 68: from r 76.5 (restart and the 4a step at r 76.44 give single-window bursts)
    if w.sum() < 2 * n: return 0.0, "", None, None
    sos = butter(4, [5.0, 45.0], btype="band", fs=1.0 / dt, output="sos"); best = (0.0, "", None, None)
    zones = sorted({k.split(":")[-1][2:-3] for k in c if k.startswith("V_") and k.endswith("[1]")})
    for z in zones:
        v = np.sqrt(sum(np.asarray(c[f"V_{z}[{i}]"], dtype=float) ** 2 for i in (1, 2, 3)) * 2 / 3) * np.sqrt(3) / np.sqrt(2)   # LL rms kV
        y = sosfiltfilt(sos, v)[w]; rr = r[w]                   # filtered over the whole record: no edge effect at the start of the window
        A = [((y[i:i + n].max() - y[i:i + n].min()) / 2, i) for i in range(0, len(y) - n, h)]
        for k in range(len(A) - 2):                              # sustained: three overlapping windows in a row (>= 1.2 s) all above the limit
            a3 = min(A[k][0], A[k + 1][0], A[k + 2][0])
            if a3 > best[0]:
                i = A[k + 2][1]; sp = np.abs(np.fft.rfft(y[i:i + n] * np.hanning(n))); fr = np.fft.rfftfreq(n, dt); best = (float(a3), z, float(rr[A[k][1]]), float(fr[int(np.argmax(sp))]))
    return best

if __name__ == "__main__" and "--state" in sys.argv:          # every finished campaign run, with its own split time
    import json; S = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "state.json"), encoding="utf-8"))
    for k, r in sorted(S["runs"].items()):
        if r["state"] != "done" or not r.get("res"): continue
        try: a, z, r0, f = check(r["name"] + "c", r["res"].get("sep"))
        except Exception as e: print(f"{k:24s} error {e!r:.80}"); continue
        print(f"{k:24s} {r['res']['outcome']:10s} sep {r['res'].get('sep')}  max {a:5.1f} kV at {z} r {r0} ({f} Hz)" + ("  WARNING" if a > LIMIT else ""), flush=True)
    sys.exit(0)
if __name__ == "__main__":
    args = [x for x in sys.argv[1:] if not x.startswith("--")]; sep = sys.argv[sys.argv.index("--sep") + 1] if "--sep" in sys.argv else None
    for rec in args:
        a, z, r0, f = check(rec, sep if len(args) == 1 else None)
        print(f"{rec:28s} max 5-45 Hz amplitude {a:5.1f} kV at {z} r {r0} ({f} Hz)" + ("  WARNING" if a > LIMIT else ""))
