r"""Granada relay refit by path offset (RUNLOG S34 sec 14, agent claude-main).

usage: python iberia_eq/pscad/gra_offset.py <run> <work> --ref v26g0600b1 --ref-work <ref build> [--gra 57.12] [--win 10]
Granada (event 3) trips by its relay: RES_Plant R1_Granada, MeasSide 0, VMF = lag(VDF, Trel) > Vt1 for Tt1. A cold rebuild
moves the r 0-76 voltage path by a few kV and with it the trip (S34 sec 9). This tool compares Granada's VMF on <run> with the
reference chain (c4t's B1 v26g0600b1) over the last --win s that both records hold, and prints the Vt1 that keeps the reference
margin at the report time: Vt1_new = Vt1_ref + mean offset (valid when the offset is flat; it prints the offset trend).
Each record is read with its own build's channel map (relay_report_thr.py trap).
"""
import argparse, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs")
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("work"); ap.add_argument("--ref", default="v26g0600b1")
ap.add_argument("--ref-work", required=True); ap.add_argument("--gra", type=float, default=57.12); ap.add_argument("--win", type=float, default=10.0)
ap.add_argument("--rms", action="store_true", help="compare the GRA bus RMS (V_GRA) instead of the relay VMF; --ref / --ref-work take comma lists (B1,B2)")
A = ap.parse_args()

def granada(run, work):
    bf = os.path.join(work, "v2.gf81_x86"); mp = open(os.path.join(bf, "v2.map"), encoding="latin-1").read(); order = []
    for x in re.findall(r'Path="Main.0..(RES_Plant.\d+.):', mp):
        if x not in order: order.append(x)
    fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read())
    cl = [[v.strip() for v in a.split(",")] for a in re.findall(r"CALL RES_PlantDyn.(.*?).\s*\n", fs, flags=re.S)]
    i, v = next((i, v) for i, v in zip(order, cl) if "Granada" in v[2])
    vt1, tt1, trel = float(v[14]), float(v[15]), float(v[28])
    fo = os.path.join(RUNS, run); fo = fo if os.path.exists(os.path.join(fo, "v2.infx")) else bf   # a stopped run: its build folder
    t, c = load(fo, "v2"); n = min(len(t), len(c[i + ":VDF"])); r = t[:n] - 12; vdf = np.asarray(c[i + ":VDF"][:n])
    vmf = np.empty_like(vdf); vmf[0] = vdf[0]; dt = r[1] - r[0]
    for k in range(1, n): vmf[k] = vmf[k - 1] + (vdf[k] - vmf[k - 1]) * dt / max(trel, dt)
    tm, trip = 0.0, None
    for k in range(n):
        tm = tm + dt if vmf[k] > vt1 else 0.0
        if tm >= tt1: trip = r[k]; break
    return r, vmf, vt1, tt1, trip

def vgra(run, work):
    """RMS line-line kV of Main V_GRA (20 ms window), the bus the relay measures with MeasSide 0; Main-level, no channel-map trap."""
    fo = os.path.join(RUNS, run); fo = fo if os.path.exists(os.path.join(fo, "v2.infx")) else os.path.join(work, "v2.gf81_x86")
    t, c = load(fo, "v2"); ph = [np.asarray(c[f"V_GRA[{k}]"]) for k in (1, 2, 3)]; n = min(len(t), *map(len, ph))
    sq = sum(p[:n] ** 2 for p in ph) / 3.0; w = max(1, int(round(0.02 / (t[1] - t[0]))))
    return t[:n] - 12, np.sqrt(np.convolve(sq, np.ones(w) / w, mode="same")) * np.sqrt(3)
r1, v1, t1, d1, g1 = granada(A.run, A.work); r0, v0, t0, d0, g0 = granada(A.ref.split(",")[-1], A.ref_work.split(",")[-1])
if A.rms:                                                         # compare the bus RMS (refs: B1 + B2 records joined)
    r1, v1 = vgra(A.run, A.work); v1 = v1 / 400
    parts = [vgra(x, w) for x, w in zip(A.ref.split(","), A.ref_work.split(","))]
    r0 = np.concatenate([p[0] for p in parts]); v0 = np.concatenate([p[1] for p in parts]) / 400; o = np.argsort(r0, kind="stable"); r0, v0 = r0[o], v0[o]
print(f"{A.ref}: Vt1 {t0:.4f} ({t0 * 400:.2f} kV) Tt1 {d0} trip r {g0}")
print(f"{A.run}: Vt1 {t1:.4f} ({t1 * 400:.2f} kV) Tt1 {d1} trip r {g1}")
end = min(r1[-1], (g1 or 1e9) - 0.2, r0[-1]); m = (r1 > end - A.win) & (r1 <= end)
off = v1[m] - np.interp(r1[m], r0, v0)
k = np.polyfit(r1[m], off * 400, 1)
print(f"VMF offset run - ref, r {end - A.win:.1f}-{end:.1f}: mean {off.mean() * 400:+.2f} kV, min {off.min() * 400:+.2f}, max {off.max() * 400:+.2f}, trend {k[0]:+.3f} kV/s")
for rr in np.arange(np.ceil(end - A.win), end + 1e-9, 2.0):
    print(f"  r {rr:5.1f}: run {np.interp(rr, r1, v1) * 400:7.2f} kV, ref {np.interp(rr, r0, v0) * 400:7.2f} kV")
print(f"ref VMF at report r {A.gra}: {np.interp(A.gra, r0, v0) * 400:.2f} kV (margin to Vt1 {(np.interp(A.gra, r0, v0) - t0) * 400:+.2f} kV)")
new = t0 + off.mean(); print(f"suggested Vt1 {new:.4f} ({new * 400:.2f} kV); build_rt --granada-dv = {new * 400:.2f} - pre-event GRA kV of the chain")
