"""What changes in a PSCAD record during the first Carmona dip (RUNLOG sec 81, agent claude-paper): bus voltages, the model's WAN voltage beside the record, every renewable plant's P / Q / current, unit Q, frequency at each bus.
usage: first_dip.py <run> <r1,r2,...>"""
import os, sys, numpy as np, swing_free as sf; from legacy_out import load
run, T = sys.argv[1], [float(x) for x in sys.argv[2].split(",")]; t, c = load(os.path.join(os.environ["PSCAD_RUNS"], run), "v2"); r = t - 12
m = lambda y, x: float(np.mean(np.asarray(y, float)[np.abs(r - x) < .02])); row = lambda n, y, f="7.1f": print(f"{n:22s}" + " ".join(f"{m(y, x):{f}}" for x in T))
print(f"{run:22s}" + " ".join(f"{x:7.2f}" for x in T))
B = sorted({n[2:-3] for n in c if n.startswith("V_") and n.endswith("[1]")}); Q = {b: np.sqrt(sum(np.asarray(c[f"V_{b}[{i}]"], float) ** 2 for i in (1, 2, 3))) for b in B}
for b in sorted(B, key=lambda b: m(Q[b], T[-1]) - m(Q[b], T[0])): row("V " + b, Q[b])
for k in ("PFR", "QFR", "RF_S", "RF_N", "M_ES", "M_PT", "PVF_MAD", "PVF_CAT", "MHV", "DR1", "DR2", "DRS", "DS1", "DS2"):
    if k in c: row(k, c[k], "7.3f" if abs(m(c[k], T[0])) < 5 else "7.0f")
D = sf.prep(run); od = sorted({k.split(":")[0] for k in c if k.startswith("RES_Plant")}, key=lambda s: int(s[10:-1])); idx = {}
import re
for q in re.finditer(r'name="[^"]*?(RES_Plant\(\d+\))[^"]*"[^>]*?index="(\d+)"', open(os.path.join(os.environ["PSCAD_RUNS"], run, "v2.infx"), encoding="latin-1").read()): idx[q[1]] = min(int(q[2]), idx.get(q[1], 1 << 30))
od = sorted(od, key=idx.get)
for u, z in zip(od, D["R"]):
    vd, vq, i_d, iq = (np.asarray(c[f"{u}:{k}"], float) for k in ("VD", "VQ", "ID", "IQ")); S = z["Sbase"]; p = (vd * i_d + vq * iq) * S; q = -(vq * i_d - vd * iq) * S
    if abs(m(p, T[0])) + abs(m(q, T[0])) > 60: row(z["name"][:12] + " " + z["bus"] + " P", p, "7.0f"); row("    Q", q, "7.0f"); row("    I pu", np.hypot(i_d, iq), "7.2f")
