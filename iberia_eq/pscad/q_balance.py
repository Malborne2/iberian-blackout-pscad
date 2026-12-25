r"""Reactive-power budget over a record window (RUNLOG S36 sec 22): who moves Q when Carmona dips after Granada (r 56-66).

usage: python iberia_eq\pscad\q_balance.py <rec:build> [--at 56.8,57.6,58.0,58.3,59,60.5,61.5,62.5,63.5,64.5,66] [--top 14]
SyncUnit Q = QOUT x Sbase (Mvar, generated > 0); RES Q = (VQ ID - VD IQ) x Sbase (generated > 0, the plant's dq frame);
PumpUnit Q = QOUT x Sbase if recorded; France tie QFR. 0.2 s means before each time; change from the first time. CAR kV for reference.
Rows: the --top largest movers by max |change|, then the group sums.
"""
import argparse, os, re, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from legacy_out import load
ap = argparse.ArgumentParser(); ap.add_argument("rb"); ap.add_argument("--at", default="56.8,57.6,58.0,58.3,59,60.5,61.5,62.5,63.5,64.5,66"); ap.add_argument("--top", type=int, default=14); ap.add_argument("--p", action="store_true", help="active power instead of Q (S36 sec 43)"); A = ap.parse_args()
rec, bld = A.rb.split(":"); W = os.environ.get("PSCAD_WORK", r"C:\PSCAD_work\claude-main"); bf = os.path.join(W, bld, "v2.gf81_x86")
m = open(os.path.join(bf, "v2.map"), encoding="latin-1").read(); f = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read())
def inst(d):
    o = list(dict.fromkeys(re.findall(r'Path="Main.0..(%s.\d+.):' % d, m))); a = [[z.strip() for z in v.split(",")] for v in re.findall(r"CALL %sDyn.(.*?).\s*\n" % d, f, flags=re.S)]
    return list(zip(o, a))
t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"), rec), "v2"); r = np.asarray(t) - 12
T = [float(x) for x in A.at.split(",")]
def mean(x, q): k = (r > q - 0.2) & (r <= q); return float(np.mean(np.asarray(x)[:len(r)][k]))
rows = []; SB = {}
x_ = open(os.path.join(W, bld, "v2.pscx"), encoding="utf-8", errors="ignore").read()   # Sbase by P0 (p_balance.py method)
for u in re.findall(r'<User [^>]*?defn="v2:SyncUnit".*?</User>', x_, re.S): q_ = dict(re.findall(r'name="(\w+)" value="([^"]*)"', u)); SB[f"{float(q_['P0']):g}"] = float(q_["Sbase"])
for i, a in inst("SyncUnit"):
    if i + (":POUT" if A.p else ":QOUT") not in c: continue
    p = next((f"{float(z):g}" for z in a if re.fullmatch(r"-?[\d.]+(E[+-]?\d+)?", z) and f"{float(z):g}" in SB), None)
    if p is None: continue
    rows.append((f"Sync P0 {p}", np.array([mean(c[i + (":POUT" if A.p else ":QOUT")], q) for q in T]) * SB[p]))
for i, a in inst("RES_Plant"):
    k = [i + ":" + q for q in ("VD", "VQ", "ID", "IQ")]
    if not all(x in c for x in k): continue
    nm = a[2][2:] if len(a) > 3 else i; sb = float(a[3]) if len(a) > 3 else 1.0
    q = -(np.asarray(c[k[1]]) * np.asarray(c[k[2]]) - np.asarray(c[k[0]]) * np.asarray(c[k[3]])) * sb   # S36 sec 28: sign fixed (VQ ID - VD IQ is absorbed Q here: Granada Q/P +0.46 with Kpf -0.465 absorbing, [CA] p.42 -165 Mvar)
    if A.p: q = (np.asarray(c[k[0]]) * np.asarray(c[k[2]]) + np.asarray(c[k[1]]) * np.asarray(c[k[3]])) * sb
    rows.append((f"RES {nm}", np.array([mean(q, x) for x in T])))
for i, a in inst("PumpUnit"):
    if i + ":QOUT" in c: rows.append((f"Pump {i}", np.array([mean(c[i + ":QOUT"], q) for q in T])))
if ("PFR" if A.p else "QFR") in c: rows.append(("France tie " + ("PFR" if A.p else "QFR"), np.array([mean(c["PFR" if A.p else "QFR"], q) for q in T])))
car = np.sqrt(sum(np.asarray(c[f"V_CAR[{j}]"]) ** 2 for j in (1, 2, 3)))
print(f"{'r':22s} " + " ".join(f"{q:7.1f}" for q in T)); print(f"{'CAR kV':22s} " + " ".join(f"{mean(car, q):7.1f}" for q in T))
d = [(nm, v - v[0]) for nm, v in rows]; d.sort(key=lambda x: -np.max(np.abs(x[1])))
print("change from the first time [" + ("MW" if A.p else "Mvar") + "] (Sync / RES: generated > 0)")
for nm, v in d[:A.top]: print(f"{nm[:22]:22s} " + " ".join(f"{x:+7.0f}" for x in v))
for g in ("Sync", "RES", "Pump"):
    s = sum((v for nm, v in d if nm.startswith(g)), np.zeros(len(T))); print(f"{'sum ' + g:22s} " + " ".join(f"{x:+7.0f}" for x in s))
