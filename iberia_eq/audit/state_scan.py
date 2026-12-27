"""Independent audit: state of every machine and plant at given times of a record, read with its own build.
usage: python iberia_eq/audit/state_scan.py <record dir> <case folder> <r,r,...> """
import os, re, sys, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pscad")); from legacy_out import load
rec, case, rs = sys.argv[1], sys.argv[2], [float(x) for x in sys.argv[3].split(",")]
B = os.path.join(case, "v2.gf81_x86"); fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(B, "Main.f"), encoding="latin-1").read()); mp = open(os.path.join(B, "v2.map"), encoding="latin-1").read()
t, c = load(rec, "v2"); r = t - 12
def calls(n, d): return [[v.strip() for v in x.split(",")] for x in re.findall(rf"CALL {n}\((.*?)\)\s*\n", fs, flags=re.S)], list(dict.fromkeys(re.findall(rf'Path="Main\(0\)\\({d}\(\d+\)):', mp)))
W = [(r > a - .05) & (r < a + .05) for a in rs]; q = lambda n, m: float(c[n][m].mean())
for nm, d in (("SyncUnitDyn", "SyncUnit"), ("PumpUnitDyn", "PumpUnit")):
    cl, od = calls(nm, d); assert len(cl) == len(od); print(d, " Pdesign | " + " | ".join(f"r{a:g}: Pmec P Q[MW,Mvar] V Efd slip_mHz" for a in rs)); tot = np.zeros((len(rs), 3))
    for u, x in zip(od, cl):
        S = float(x[1]); o = []
        for i, m in enumerate(W):
            a = [q(u + ":TMECH", m) * S, q(u + ":POUT", m) * S, q(u + ":QOUT", m) * S, q(u + ":VIT[1]", m), q(u + ":EFD0ch", m), 1000 * (q(u + ":Wspd", m) / 2 / np.pi - 50)]; o.append("%6.0f %6.0f %6.0f %.3f %5.2f %5.0f" % tuple(a))
            if S < 5000: tot[i] += a[:3]
        print(f"  {x[0]:6s} S{S:7.0f} P0{float(x[6]):7.0f} Q0{float(x[7]):6.0f} | " + " | ".join(o))
    print("   sum (S<5000):", tot.round(0).tolist())
cl, od = calls("RES_PlantDyn", "RES_Plant"); assert len(cl) == len(od); print("RES  | " + " | ".join(f"r{a:g}: P Q[MW,Mvar] VDF |I| share trip" for a in rs)); tot = np.zeros((len(rs), 2))
for u, x in zip(od, cl):
    S = float(x[3]); o = []
    for i, m in enumerate(W):
        vd, vq, i_d, iq = (c[u + ":" + k][m] for k in ("VD", "VQ", "ID", "IQ")); P = S * float((vd * i_d + vq * iq).mean()); Q = S * float((vd * iq - vq * i_d).mean()); tot[i] += (P, Q)
        o.append(f"{P:6.0f} {Q:6.0f} {q(u + ':VDF', m):.3f} {np.hypot(i_d, iq).mean():.2f} {q(u + ':STGSH', m):.2f} {q(u + ':TRIP', m):.0f}")
    print(f"  {x[2]:16s} S{S:6.0f} | " + " | ".join(o))
print("   sum:", tot.round(0).tolist()); print("France AC", [round(q("PFR", m)) for m in W], "Q", [round(q("QFR", m)) for m in W])
