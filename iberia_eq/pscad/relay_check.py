r"""Named-relay logic replayed on a record's own VDF (RUNLOG S34c sec 86, agent claude-main): does fullnet_swing's relay=1 logic
(RES_Plant.f stage 1 as documented there: VMF = lag(VDF, Trel) > Vt1 for Tt1, resetting on-delay, latched) give the record's trip
times when fed the recorded VDF? If not, the closed loop cannot work and the logic / parameters are wrong.

usage: python iberia_eq/pscad/relay_check.py <run> [--work <build folder>] [--from 76.0]
"""
import argparse, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load, WORK
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--work"); ap.add_argument("--from", dest="x0", type=float, default=76.0)
A = ap.parse_args(); work = A.work or os.path.join(WORK, re.sub(r"(c|c1|c2)$", "", A.run))
t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"), A.run), "v2"); r = t - 12
bf = os.path.join(work, "v2.gf81_x86"); mp = open(os.path.join(bf, "v2.map"), encoding="latin-1").read(); order = []
for x in re.findall(r'Path="Main.0..(RES_Plant.\d+.):', mp):
    if x not in order: order.append(x)
fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read())
cl = [[x.strip() for x in a.split(",")] for a in re.findall(r"CALL RES_PlantDyn.(.*?).\s*\n", fs, flags=re.S)]
k0 = int(np.searchsorted(r, A.x0))
print(f"{'plant':16s} {'Vt1':>6s} {'Tt1':>5s} {'Trel':>5s} | {'rec TRIP':>8s} {'logic':>7s} | VDF max (r<trip)  VDF at rec trip - Tt1")
for i, v in zip(order, cl):
    nm = v[2][2:]
    if not nm.startswith("R"): continue
    Vt1, Tt1, Trel = float(v[14]), float(v[15]), float(v[28])
    tr = c.get(i + ":TRIP"); trec = r[np.argmax(tr > 0.5)] if tr is not None and (tr > 0.5).any() else np.nan
    vdf = np.asarray(c[i + ":VDF"]); vm = vdf[k0]; tm = 0.0; tl = np.nan
    for k in range(k0 + 1, len(r)):
        d = r[k] - r[k - 1]; vm += (vdf[k] - vm) * min(1.0, d / max(Trel, d)); tm = tm + d if vm > Vt1 else 0.0
        if tm >= Tt1 - 1e-9: tl = r[k]; break
    kt = int(np.searchsorted(r, trec)) if np.isfinite(trec) else len(r) - 1
    kd = int(np.searchsorted(r, trec - Tt1)) if np.isfinite(trec) else kt
    print(f"{nm:16s} {Vt1:6.4f} {Tt1:5.2f} {Trel:5.2f} | {trec:8.2f} {tl:7.2f} | {np.max(vdf[k0:kt]) if kt > k0 else np.nan:.4f}  {vdf[kd]:.4f}")
# S34c sec 87: zone aggregates (RES_Plant type >= 2): stage 1 = lag(VDF, Trel) > Vt1 for Tt1, stages 2 / 3 = VDF > Vt2 / Vt3 for
# Tt2 / Tt3 (fullnet aggcl logic), vs the recorded remaining share STGSH (first drop below each cumulative step)
print(f"\n{'aggregate':12s} stage: Vt  Tt  share | logic trip | recorded STGSH step")
for i, v in zip(order, cl):
    if float(v[20]) < 2: continue
    nm = v[2][2:]; Vt = [float(v[14]), float(v[16]), float(v[18])]; Tt = [float(v[15]), float(v[17]), float(v[19])]
    sh = [float(v[21]), float(v[22]), float(v[23])]; Trel = float(v[28])
    vdf = np.asarray(c[i + ":VDF"]); st = np.asarray(c[i + ":STGSH"]) if (i + ":STGSH") in c else None
    vm = vdf[k0]; tm = [0.0] * 3; tr = [np.nan] * 3
    for k in range(k0 + 1, len(r)):
        d = r[k] - r[k - 1]; vm += (vdf[k] - vm) * min(1.0, d / max(Trel, d))
        for q, x in enumerate((vm, vdf[k], vdf[k])):
            if np.isnan(tr[q]):
                tm[q] = tm[q] + d if x > Vt[q] else 0.0
                if tm[q] >= Tt[q] - 1e-9: tr[q] = r[k]
    rec = []
    if st is not None:
        for lev in (st[k0] - 0.01, ):
            j = np.flatnonzero(st[k0:] < lev); rec.append(r[k0 + j[0]] if len(j) else np.nan)
        rec.append(f"STGSH {st[k0]:.2f} -> {st[-1]:.2f}; steps at " + " ".join(f"{r[k0 + j]:.2f}" for j in np.flatnonzero(np.abs(np.diff(st[k0:])) > 0.02)[:6]))
    print(f"{nm:12s} " + " | ".join(f"{Vt[q]:.4f} {Tt[q]:.2f} {sh[q]:.2f}" for q in range(3)) + " | " + " ".join(f"{x:.2f}" for x in tr) + " | " + " ".join(str(x) for x in rec))
