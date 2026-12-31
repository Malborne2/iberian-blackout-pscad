"""Settings that switch at r 76 (case v112ge2 -> v112ge2Cw): could the new relay values sit in the case from r 0? (paper 2026-12-31)
Every changed relay stage is checked against every plant signal of v112kb1 (r 0-55) and v112ge2b (r 55-76), because PSCAD renumbers
RES_Plant(n) per build: relay input = VDF lagged Trel, on-delay Tt, stage 1 of single plants and zone stage 3 also with the 5 % reset
hysteresis of patch_hyst. usage: python settings_class.py  (run folders C:/PSCAD_work/claude-main)"""
import re, collections, numpy as np
from scipy.signal import lfilter
from scipy.optimize import linear_sum_assignment
import v112_run as v
def rd(d):
    x = open(f"{v.W}/{d}/v2.pscx", encoding="utf-8", errors="ignore").read()
    return [dict(re.findall(r'<param name="([^"]*)" value="([^"]*)"', u[0])) for u in re.finditer(r'<User [^>]*?defn="v2:RES_Plant"[^>]*>.*?</User>', x, re.S)]
A, B = rd("v112ge2"), rd("v112ge2Cw")
rec = {}
for n in ("v112kb1", "v112ge2b"):
    t, c = v.load(f"{v.W}/v2_runs/{n}", "v2"); r = np.asarray(t) - 12; rec[n] = (r, c)
    w = r < 76
    print(f"{n}: r {r[0]:.1f}..{r[w][-1]:.1f}")
    print("  BRKMA max", max(float(np.max(np.asarray(x, float)[:len(r)][w])) for k, x in c.items() if k.endswith("BRKMA")))
    print("  PV2 share tripped max", max(float(np.max(np.asarray(x, float)[:len(r)][w])) for k, x in c.items() if "PV2s_" in k))
    print("  RES_Plant channels:", sorted({k.split(":")[1] for k in c if k.startswith("RES_Plant(")}))
def held(y, vt, tt, dt, hy):
    on = False; run = best = 0.0
    for val in y:
        on = val >= vt * (1 - hy * on); run = run + dt if on else 0.0; best = max(best, run)
        if best >= tt: return True
    return False
# PSCAD numbers RES_Plant(n) differently in each build. pscx instance i = channel CH[i] of v112kgCwc (matched by the trip times of a
# simulated relay, errors <= 0.23 s); the records are then chained exactly where one continues another (identical waveforms).
CH = [0, 7, 1, 3, 4, 2, 6, 18, 5, 8, 9, 10, 19, 11, 12, 20, 15, 17, 13, 16, 14]
for n in ("v112kgb", "v112kgCwc"):
    t_, c_ = v.load(f"{v.W}/v2_runs/{n}", "v2"); rec[n] = (np.asarray(t_) - 12, c_)
def chan(n, k, s): return np.asarray(rec[n][1][f"RES_Plant({k}):{s}"], float)[:len(rec[n][0])]
def chain(a, b, lo, hi):
    """channel of record b for every channel of record a, from the window lo..hi (report time) they share"""
    g = np.arange(lo, hi, 0.001); C = np.zeros((21, 21))
    for i in range(21):
        for j in range(21):
            C[i, j] = sum(np.sqrt(np.mean((np.interp(g, rec[a][0], chan(a, i, s)) - np.interp(g, rec[b][0], chan(b, j, s))) ** 2)) for s in ("VDF", "ID", "IQ"))
    i_, j_ = linear_sum_assignment(C); worst = max(C[i, j] for i, j in zip(i_, j_))
    print(f"chain {a} -> {b}: worst matched difference {worst:.5f}"); assert worst < 1e-3
    return dict(zip(i_.tolist(), j_.tolist()))
cw2kg = chain("v112kgCwc", "v112kgb", 76.001, 76.05); kg2ge = chain("v112kgb", "v112ge2b", 55.1, 57.0); ge2kb = chain("v112ge2b", "v112kb1", 55.001, 55.05)
MAP = {"v112ge2b": [kg2ge[cw2kg[CH[i]]] for i in range(21)]}; MAP["v112kb1"] = [ge2kb[k] for k in MAP["v112ge2b"]]
del rec["v112kgb"], rec["v112kgCwc"]
print("channel of each pscx instance:", MAP)
own = []
cache = {}
def sig(n, tau):
    if (n, tau) not in cache:
        r, c = rec[n]; dt = float(np.median(np.diff(r))); al = dt / (tau + dt); w = (r > r[0] + 1) & (r < 76)
        cache[n, tau] = (dt, {k: lfilter([al], [1, al - 1], np.asarray(x, float)[:len(r)], zi=[float(x[0]) * (1 - al)])[0][w] for k, x in c.items() if k.startswith("RES_Plant(") and k.endswith(":VDF")})
    return cache[n, tau]
hits = collections.defaultdict(list); done = 0
for i, (p, q) in enumerate(zip(A, B)):
    ch = [k for k in ("Vt1", "Tt1", "Vt2", "Tt2", "Vt3", "Tt3", "Trel") if float(p.get(k)) != float(q.get(k))]
    for s in "123":
        if not ({f"Vt{s}", f"Tt{s}", "Trel"} & set(ch)): continue
        vt, tt, tau = float(q[f"Vt{s}"]), float(q[f"Tt{s}"]), float(q["Trel"]); done += 1
        hy = 0.05 if (s == "3" and float(q.get("Nsub", 1)) >= 1.5) or (s == "1" and float(q.get("Nsub", 1)) < 1.5 and tt >= 0.45) else 0.0
        for n in rec:
            dt, S = sig(n, tau)
            for k, y in S.items():
                if k == f"RES_Plant({MAP[n][i]}):VDF" and y.max() >= vt * (1 - 0.0) and held(y, vt, tt, dt, hy): own.append((i, s, n, float(y.max())))
                if y.max() >= vt and held(y, vt, tt, dt, hy): hits[i, s].append(f"{n} {k.split(':')[0]} max {y.max():.4f}")
print(f"\n{done} changed relay stages checked; held by at least one signal: {len(hits)}")
for (i, s), h in sorted(hits.items()):
    p, q = A[i], B[i]
    print(f" RES_Plant {i} (Sbase {q.get('Sbase')}, Nsub {q.get('Nsub')}) stage {s}: Vt {p[f'Vt{s}']}->{q[f'Vt{s}']} Tt {p[f'Tt{s}']}->{q[f'Tt{s}']} Trel {p['Trel']}->{q['Trel']} :: " + "; ".join(h[:4]) + (f" (+{len(h) - 4})" if len(h) > 4 else ""))
print("own signal holds a changed setting before r 76:", own or "none")
# first relay operation per plant over r 0-76 (records joined), G settings with plain compares against the stage-C settings and hysteresis
HYP = {171.11, 588.89, 130.0}                              # hyplain (stagec_night_v112ge2C.txt): single plants without hysteresis
def first(i, p, hyst):
    tau = float(p["Trel"]); hits_ = []
    r = np.concatenate([rec["v112kb1"][0][rec["v112kb1"][0] < 55.0], rec["v112ge2b"][0][(rec["v112ge2b"][0] >= 55.0) & (rec["v112ge2b"][0] < 76.0)]])
    y = np.concatenate([np.asarray(rec[n][1][f"RES_Plant({MAP[n][i]}):VDF"], float)[:len(rec[n][0])][(rec[n][0] < 55.0) if n == "v112kb1" else ((rec[n][0] >= 55.0) & (rec[n][0] < 76.0))] for n in ("v112kb1", "v112ge2b")])
    dt = float(np.median(np.diff(r))); al = dt / (tau + dt); y = lfilter([al], [1, al - 1], y, zi=[y[0] * (1 - al)])[0]
    start = np.searchsorted(r, 1.0)
    for s in "123":
        vt, tt, ns = float(p[f"Vt{s}"]), float(p[f"Tt{s}"]), float(p.get("Nsub", 1))
        hy = 0.05 if hyst and ((s == "3" and ns >= 1.5) or (s == "1" and ns < 1.5 and tt >= 0.45 and round(float(p["Sbase"]), 2) not in HYP)) else 0.0
        if y[start:].max() < vt: continue
        on = False; run = 0.0
        for j in range(start, len(y)):
            on = y[j] >= vt * (1 - hy * on); run = run + dt if on else 0.0
            if run >= tt: hits_.append((round(float(r[j]), 2), int(s))); break
    return min(hits_) if hits_ else None
print("first relay operation before r 76: (r, stage)")
for i, (p, q) in enumerate(zip(A, B)):
    g, c_hy, c_pl = first(i, p, False), first(i, q, True), first(i, q, False)
    if g or c_hy or c_pl: print(f"  Sbase {q['Sbase']:>8}: G settings {g}; stage-C settings from r 0 {c_hy}; same without hysteresis {c_pl}")
# the list (sec 448): every parameter line of case_diff v112ge2 -> v112ge2Cw, classed A (dormant before r 76), B (acts before r 76), C (unused in both)
import subprocess, sys, os
D = subprocess.run([sys.executable, os.path.join(v.HERE, "case_diff.py"), "v112ge2", "v112ge2Cw"], cwd=v.W, capture_output=True, text=True).stdout.splitlines()
rows, n = [], collections.Counter(); ires = None
for l in D:
    m = re.match(r"(\S+) (\d+) (.*?) (\S+) (\S+) -> (\S+)$", l)
    if not m: continue
    d, i, who, par, a_, b_ = m.groups(); i = int(i); cls = "A"
    if d == "master:datalabel": cls = "B"
    elif d == "v2:RES_Plant":
        p, q = A[i], B[i]
        if par == "Tforce": cls = "C" if min(float(a_), float(b_)) >= 1e5 else "A"
        elif par[:2] in ("Vt", "Tt") and min(float(p["Vt" + par[-1]]), float(q["Vt" + par[-1]])) >= 1.2: cls = "C"
        elif abs(float(a_) - float(b_)) <= 1e-4 * abs(float(b_)): cls = "C"
    n[cls] += 1
    rows.append(f"| {cls} | {d.split(':')[1]} {i} {who.replace('P0', '').strip() or (A[i].get('Sbase') if d == 'v2:RES_Plant' else '')} | {par} | {a_} | {b_} |")
open(os.path.join(v.HERE, "logs_s36", "settings_class_v112ge2.md"), "w", encoding="utf-8", newline="\n").write("| class | component | parameter | up to r 76 | from r 76 |\n|---|---|---|---|---|\n" + "\n".join(rows) + "\n")
print("parameter lines:", len(rows), dict(n)); print("\n".join(l for l in D if l.startswith("COUNT")))
