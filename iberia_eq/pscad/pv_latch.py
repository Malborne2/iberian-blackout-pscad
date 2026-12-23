r"""Offline replica of the rooftop-PV overvoltage latch of build_v2 (track mode) on recorded bus voltages (RUNLOG S36).
Per Spanish load bus: s = latched max of clip((VF - PVr) * G - PVo, 0, 1); tripped MW = s * PVm_gain * P_load.
VF = 20 ms real pole on the bus RMS (pu of 400 kV); PVr = VF held from r 0 (validated against the recorded PVr_MAD / PVF_MAD).
Optional --alt "dv0:dv1:mw": the same with another band (kV above PVr, total MW at s = 1 shared by load) for screening.
usage: python iberia_eq\pscad\pv_latch.py <build folder> <run> [<run> ...] [--alt 0:40:268] [--fig out.png]
"""
import argparse, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("build"); ap.add_argument("runs", nargs="+"); ap.add_argument("--alt", action="append", default=[])
ap.add_argument("--fig"); ap.add_argument("--at", default="10,30,50,55,57,57.6,58,60,65,70,75.9"); A = ap.parse_args()
f = open(os.path.join(A.build, "v2.gf81_x86", "Main.f"), encoding="latin-1").read()
G = {m[0]: float(m[1]) for m in re.findall(r"PVa_(\w+) = ([\d.Ee+-]+) \* PVx_", f)}
O = {m[0]: float(m[1]) for m in re.findall(r"PVo_(\w+) = ([\d.Ee+-]+)\s*\n", f)}
K = {m[0]: float(m[1]) for m in re.findall(r"PVm_(\w+) = ([\d.Ee+-]+) \* PVs_", f)}
R = {m[0]: float(m[1]) for m in re.findall(r"RLoad_(\w+)g = ([\d.Ee+-]+) \* XRLoad_", f)}
B = sorted(set(G) & set(O) & set(K) & set(R)); RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs")
T, VF = [], {b: [] for b in B}; rec = {}
for run in A.runs:
    t, c = load(os.path.join(RUNS, run), "v2")
    for b in B:
        ph = [np.asarray(c[f"V_{b}[{j}]"]) for j in (1, 2, 3)]; n = min(len(t), *map(len, ph)); q = pmu(t[:n], *(x[:n] for x in ph), cycles=1)
        if b == B[0]: tq = q["t"]
        VF[b].append(np.interp(tq, q["t"], q["V"] / 400.0))
    T.append(tq - 12)
    for k in ("PVF_MAD", "PVr_MAD"):
        if k in c: x = np.asarray(c[k]); rec.setdefault(k, []).append((t[:len(x)] - 12, x))
r = np.concatenate(T); dt = np.gradient(r)
OFF = [0.0]
def latch(b, g, o, kk):
    v = np.concatenate(VF[b]); vf = np.empty_like(v); vf[0] = v[0]
    for i in range(1, len(v)): vf[i] = vf[i - 1] + (v[i] - vf[i - 1]) * min(1.0, max(dt[i], 0) / 0.02)
    ref = vf[np.searchsorted(r, 0.0)] + OFF[0]; s = np.maximum.accumulate(np.clip((vf - ref) * g - o, 0, 1)); P = (400 * ref) ** 2 / R[b]
    return s * kk * P, ref, P
if "PVr_MAD" in rec: OFF[0] = rec["PVr_MAD"][0][1][0] - latch("MAD", G["MAD"], O["MAD"], K["MAD"])[1]; print(f"PVr offset from the recorded PVr_MAD: {OFF[0]:+.5f} pu (held reference lags VF at r 0; applied to every bus)")
cases = [("model", None)] + [(a, tuple(map(float, a.split(":")))) for a in A.alt]; out = {}
Ptot = None
for name, alt in cases:
    tot = 0
    for b in B:
        if alt is None: mw, ref, P = latch(b, G[b], O[b], K[b])
        else:
            if Ptot is None: Ptot = sum((400 * np.concatenate(VF[x])[np.searchsorted(r, 0.0)]) ** 2 / R[x] for x in B)
            d0, d1, mwt = alt; g = 400.0 / (d1 - d0); mw, ref, P = latch(b, g, d0 * g / 400.0, mwt / Ptot)
        tot = tot + mw
        if name == "model" and b == "MAD": print(f"MAD replica: PVr {ref:.5f}, PVF at r 57 / 58 / 75.9 = " + " / ".join(f"{1 + mw[np.searchsorted(r, a)] / P:.5f}" for a in (57, 58, 75.9)))
    out[name] = tot
for k, v in rec.items(): print(k, "recorded at r 57 / 58 / 75.9:", " / ".join(f"{np.interp(a, np.concatenate([x[0] for x in v]), np.concatenate([x[1] for x in v])):.5f}" for a in (57, 58, 75.9)))
at = [float(x) for x in A.at.split(",")]; print("PV tripped MW  r: " + " ".join(f"{a:7.1f}" for a in at))
for name, tot in out.items(): print(f"{name:14s}   " + " ".join(f"{tot[np.searchsorted(r, a)]:7.0f}" for a in at))
print("report [FR] Fig 4-80: +77 MW over r 0-57 (154 -> 231 MW), ~+30-40 MW more by r 70 (read from the figure)")
if A.fig:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(9, 4))
    for name, tot in out.items(): ax.plot(r, tot, label=name)
    ax.plot([0, 57, 63, 70], [0, 77, 95, 110], "k--", label="[FR] Fig 4-80 (read)"); ax.axvline(57.22, color="grey", lw=.5)
    ax.set_xlabel("r = t - 12:32:00 [s]"); ax.set_ylabel("LV PV tripped since r 0 [MW]"); ax.legend(); ax.grid(alpha=.3); fig.tight_layout(); fig.savefig(A.fig, dpi=110)
if len(A.alt) == 1 and os.environ.get("PV_PLAN"):   # S36: driver compensation plan for the new band (patch_pvband.py arguments)
    psum = float(os.environ.get("PV_PSUM", 20590.0)); d0, d1, mwt = map(float, A.alt[0].split(":"))
    seg = [12 + 4 * k for k in range(14)] + [64.5]; old = out["model"]; new = out[A.alt[0]]; dl = old - new
    inc = [(np.interp(b - 12, r, dl) - np.interp(a - 12, r, dl)) / psum for a, b in zip(seg[:-1], seg[1:])]
    print(f"PLAN gain G {400.0 / (d1 - d0):.6g}  PVo {d0 / (d1 - d0):.6g}  PVm {mwt / Ptot:.6g}  (Ptot {Ptot:.0f} MW, psum {psum:g})")
    print("PLAN dsg increments (add to the 14 DSG upramp Y2): " + ",".join(f"{x:+.6f}" for x in inc))
    print(f"PLAN residual old-new after r 52.5: r 55 {np.interp(55, r, dl):.0f}  r 57 {np.interp(57, r, dl):.0f}  MW (not compensated)")
