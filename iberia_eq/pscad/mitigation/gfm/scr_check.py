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
ap = argparse.ArgumentParser(); ap.add_argument("--scr", default="2.7,2.2"); ap.add_argument("--relays", default="", help="stage-C case pscx,B2 run: list the network relays whose margin lies between the gfl0 and gfm VMF rise (fact for rule d)"); A = ap.parse_args(); ROOT = r"C:\PSCAD_work\claude-main\gfm"; T1 = 2.0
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
if A.relays:                                                                     # fact for rule d (no change of the rule): margin Vt - VDF(r 74-75.8) per relay stage vs the bench rises
    import re, xml.etree.ElementTree as ET
    pscx, b2 = A.relays.split(","); W = os.environ.get("PSCAD_WORK", r"C:\PSCAD_work\claude-main"); R = os.environ.get("PSCAD_RUNS", os.path.join(W, "v2_runs"))
    t, v = V("A6s2.7p", "gfl0"); f0 = vmf(t, v); pre0 = float(f0[(t > T1 - 0.3) & (t < T1)].mean()); d0 = float(f0[t > T1].max()) - pre0
    t, v = V("A6s2.7p", "gfm"); f1 = vmf(t, v); pre1 = float(f1[(t > T1 - 0.3) & (t < T1)].mean()); d1 = float(f1[t > T1].max()) - pre1
    bf = os.path.join(W, re.sub(r"b$", "", b2), "v2.gf81_x86"); order = []
    for x in re.findall(r'Path="Main.0..(RES_Plant.\d+.):', open(os.path.join(bf, "v2.map"), encoding="latin-1").read()):
        if x not in order: order.append(x)
    fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read()); tb, cb = load(os.path.join(R, b2), "v2"); m = (tb - 12 > 74) & (tb - 12 < 75.8)
    vdf = {f"{float([q.strip() for q in a.split(',')][3]):g}": float(cb[i + ":VDF"][m].mean()) for i, a in zip(order, re.findall(r"CALL RES_PlantDyn.(.*?).\s*\n", fs, flags=re.S))}
    pv = lambda u: {q.get("name"): q.get("value") for q in u.iter("param")}; hit = []
    print(f"\nrule d fact: bench VMF rise after the 10 deg jump at SCR 2.7: gfl0 {d0:.4f} pu, gfm {d1:.4f} pu (pre-event {pre0:.4f} / {pre1:.4f})")
    for u in ET.parse(pscx).getroot().iter("User"):
        if u.get("defn") == "v2:RES_Plant":
            q = pv(u); sb = f"{float(q['Sbase']):g}"; x0 = vdf.get(sb)
            for st in ("1", "2", "3"):
                vt = float(q.get("Vt" + st, "9")); sh = float(q.get("Share" + st, "1" if st == "1" else "0"))
                if vt >= 1.4 or (st != "1" and sh <= 0) or x0 is None: continue
                mg = vt - x0; tag = "BETWEEN" if d0 < mg <= d1 else ("below gfl0 rise" if mg <= d0 else "")
                if tag: hit.append((sb, st, vt, x0, mg, tag))
    for h in sorted(hit, key=lambda h: h[4]): print(f"  Sbase {h[0]:>8s} stage {h[1]}: Vt {h[2]:.4f}, VDF(r 75) {h[3]:.4f}, margin {h[4]:+.4f} pu  {h[5]}")
    print(f"  {sum(h[5] == 'BETWEEN' for h in hit)} relay stages lie between the two rises (a timer would start with gfm and not with gfl0)")
sys.exit(1 if bad else 0)
