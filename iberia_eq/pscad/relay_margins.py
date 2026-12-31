"""Every plain or latched overvoltage stage of the v112r relay set on the stored signals at full step, and each margin below
0.0005 pu (paper 2026-12-31). Settings: the built case v112ge2Cw, Granada and Badajoz 4a plain, the other single plants with
Tt1 >= 0.45 s and zone stage 3 latched (patch_hyst.py). Signals: VDF of v112kb1 (r 1-55), v112ge2b (55-76), run E v112ge2Cwc
(76 on). Stage 1 reads VDF lagged by Trel, stages 2 and 3 read VDF. Margin = smallest shift of the signal that makes a stage
operate / not operate before r 81, or moves its time by more than 0.2 s.  usage: python relay_margins.py [Vt1_4a Tt1_4a]"""
import re, sys
import numpy as np
from scipy.signal import lfilter
import v112_run as v
PLAIN = ("171.11", "588.89", "130.00", "646.67", "394.44"); END = 81.0
def build(b):
    bf = f"{v.W}/{b}/v2.gf81_x86"; fs = re.sub(r"&\s*\n\s*&", "", open(bf + "/Main.f", encoding="latin-1").read())
    cl = [[q.strip().strip("'") for q in a.split(",")] for a in re.findall(r"CALL RES_PlantDyn\((.*?)\)\s*\n", fs, flags=re.S)]
    order = list(dict.fromkeys(re.findall(r'Path="Main.0..(RES_Plant.\d+.):', open(bf + "/v2.map", encoding="latin-1").read())))
    return {a[2]: (o, a) for o, a in zip(order, cl)}
def sig(rec, b):
    B = build(b); t, c = v.load(f"{v.W}/v2_runs/{rec}", "v2"); r = np.asarray(t) - 12
    return r, {k: np.asarray(c[o + ":VDF"], float)[:len(r)] for k, (o, a) in B.items()}
P = [sig("v112kb1", "v112k"), sig("v112ge2b", "v112ge2"), sig("v112ge2Cwc", "v112ge2Cw")]
CUT = [(1.0, 55.0), (55.0, 76.0), (76.0, END)]
r = np.concatenate([p[0][(p[0] >= a) & (p[0] < b)] for p, (a, b) in zip(P, CUT)]); dt = float(np.median(np.diff(r)))
case = build("v112ge2Cw")
def oper(x, vt, tt, latch):
    on = x >= vt
    if latch:                                   # held from the pick-up until below 0.95 vt
        i = np.arange(len(x)); lastup = np.maximum.accumulate(np.where(on, i, -1)); lastdrop = np.maximum.accumulate(np.where(x < 0.95 * vt, i, -1)); on = lastup > lastdrop
    m = np.concatenate(([0], on.astype(np.int8), [0])); d = np.diff(m); a, b = np.flatnonzero(d == 1), np.flatnonzero(d == -1)
    n = int(round(tt / dt)); k = np.flatnonzero(b - a >= n)
    return float(r[min(a[k[0]] + n, len(r) - 1)]) if len(k) else None
def differs(t0, t1): return (t0 is None) != (t1 is None) or (t0 is not None and abs(t1 - t0) > 0.2)
rows, early, count = [], [], 0
for flag, (o, a) in case.items():
    sb, nsub = f"{float(a[3]):.2f}", float(a[20]); vts, tts, sh = [float(a[i]) for i in (14, 16, 18)], [float(a[i]) for i in (15, 17, 19)], [float(a[i]) for i in (21, 22, 23)]
    trel = float(a[-1])
    if flag == "T_R2_Badajoz4a" and len(sys.argv) > 2: vts[0], tts[0] = float(sys.argv[1]), float(sys.argv[2])
    raw = np.concatenate([p[1][flag][(p[0] >= c) & (p[0] < d)] for p, (c, d) in zip(P, CUT)])
    al = dt / (trel + dt); lag = lfilter([al], [1, al - 1], raw, zi=[raw[0] * (1 - al)])[0]
    for st in range(3):
        if sh[st] <= 0 or vts[st] >= 1.45: continue
        x = lag if st == 0 else raw
        latch = (st == 0 and nsub < 1.5 and tts[0] >= 0.45 and sb not in PLAIN) or (st == 2 and tts[2] >= 0.45)
        t0 = oper(x, vts[st], tts[st], latch); count += 1
        if t0 is not None and t0 < 76: early.append((flag, st + 1, round(t0, 3)))
        for k in range(1, 51):
            d = k * 1e-5; ch = [(s, oper(x + s, vts[st], tts[st], latch)) for s in (d, -d)]
            hit = [(s, t) for s, t in ch if differs(t0, t)]
            if hit:
                s, t = hit[0]; rows.append((d, flag, sb, st + 1, "latched" if latch else "plain", vts[st], tts[st], t0, s, t)); break
print(f"{count} stages checked, dt {dt * 1000:.2f} ms; operate before r 76: {early}")
print(f"{len(rows)} stages with a margin of 0.0005 pu or less:")
f = lambda t: "none" if t is None else f"r {t:.2f}"
for d, flag, sb, st, kind, vt, tt, t0, s, t in sorted(rows):
    print(f"  {d:.5f} pu  {flag} ({sb}) stage {st} {kind} Vt {vt:.4f} Tt {tt:g}: {f(t0)}; shift {s:+.5f} -> {f(t)}")
