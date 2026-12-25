r"""Weak-grid check of the grid-forming plant at the network's own SCR (paper session 2026-12-25; rules set before the runs).

usage: python iberia_eq/pscad/mitigation/gfm/scr_check.py [--scr 2.7,2.2]
Cases from gate_a.py: A6s<scr>v, A6s<scr>p, A6s<scr>f, A8s<scr> for gfl0, gfl1, gfm. V = |v_dq| at the plant terminal, 100 us samples.
 a. 100-1000 Hz rms of V for gfm at most 1.5 x gfl0 at the same SCR and test (last 0.5 s);
 b. no growth: last 0.5 s at most 1.2 x the 0.5 s before the event;
 c. 2-100 Hz rms of V below 0.02 pu (last 0.5 s);
 d. relay input VMF (V through 0.15 s lag) of gfm not above gfl0's maximum + 0.005 pu (no timer start where gfl0 has none).
SCR 2.7 must pass; 2.2 is information."""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(os.path.dirname(HERE))); from legacy_out import load
ap = argparse.ArgumentParser(); ap.add_argument("--scr", default="2.7,2.2"); A = ap.parse_args(); ROOT = r"C:\PSCAD_work\claude-main\gfm"; T1 = 2.0
def V(t_, p):
    t, c = load(os.path.join(ROOT, f"{t_}_{p}", "gfmb.gf81_x86"), "gfmb"); pre = [k for k in c if k.endswith(":VD")][0].split(":")[0]
    return t, np.hypot(c[pre + ":VD"], c[pre + ":VQ"])
def band(t, v, w, lo, hi):
    x = v[w] - v[w].mean(); n = len(x); F = np.fft.rfftfreq(n, t[1] - t[0]); X = np.fft.rfft(x * np.hanning(n)) / (n / 2) * np.sqrt(8 / 3) / np.sqrt(2)
    b = (F >= lo) & (F <= hi); return float(np.sqrt(np.sum(np.abs(X[b]) ** 2)))
def vmf(t, v): f = np.empty_like(v); f[0] = v[0]; a = (t[1] - t[0]) / 0.15; [f.__setitem__(i, f[i - 1] + a * (v[i] - f[i - 1])) for i in range(1, len(v))]; return f
bad = 0
for s in A.scr.split(","):
    for tst in (f"A6s{s}v", f"A6s{s}p", f"A6s{s}f", f"A8s{s}"):
        R = {}
        for p in ("gfl0", "gfl1", "gfm"):
            try: t, v = V(tst, p)
            except Exception as e: R[p] = None; continue
            end = t > t[-1] - 0.5; pre = (t > T1 - 0.5) & (t < T1); R[p] = dict(hf=band(t, v, end, 100, 1000), hf0=band(t, v, pre, 100, 1000), lf=band(t, v, end, 2, 100), vmf=float(vmf(t, v)[t > T1].max()))
        g, r0 = R.get("gfm"), R.get("gfl0")
        if not g or not r0: print(f"{tst}: missing {[k for k, x in R.items() if not x]}"); continue
        ok = {"a": g["hf"] <= 1.5 * r0["hf"], "b": g["hf"] <= 1.2 * g["hf0"], "c": g["lf"] < 0.02, "d": g["vmf"] <= r0["vmf"] + 0.005}
        must = s == "2.7"; bad += must and not all(ok.values())
        print(f"{tst:9s} {'MUST' if must else 'info'} {'PASS' if all(ok.values()) else 'FAIL'}  " + "  ".join(f"{p}: hf {x['hf']:.4f} (pre {x['hf0']:.4f}) lf {x['lf']:.4f} VMFmax {x['vmf']:.4f}" for p, x in R.items() if x)
              + "  | " + " ".join(f"{k}:{'ok' if v_ else 'FAIL'}" for k, v_ in ok.items()))
sys.exit(1 if bad else 0)
