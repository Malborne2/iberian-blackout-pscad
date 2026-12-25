r"""Granada trip mechanism across builds (RUNLOG claude-sld sec 12): relay input against threshold, and divergence growth.

usage: python iberia_eq\pscad\sld2\granada_check.py --runs <name>=<b1 rec>,<b2 rec>,<b1 work>,<b2 work> [...]
                 --diverge <ref stage-A rec>=<rec>[,<rec>..] [--out figs\granada_check.png]
A record is a folder with v2.infx and v2_*.out (a run folder or a build's v2.gf81_x86); a work is a build folder.
Per run: Granada instance from each build's Main.f (as granada_thr.py), VDF and TRIP from the records, VMF = lag(VDF, Trel)
as RES_Plant.f, threshold Vt1 held for Tt1. Prints the trip time, VMF and its slow mean (2 s) at fixed r, and whether the
trip comes on a slow ramp of the relay input or on an oscillation peak (read panel 1: VMF and its 2 s mean).
Panel 3: |difference| of V_GRA_TS[1] against the reference stage-A record, log scale (round-off growth).
"""
import argparse, os, re, sys
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
from legacy_out import load
from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("--runs", nargs="+", required=True); ap.add_argument("--diverge")
ap.add_argument("--out", default=os.path.join(os.path.dirname(HERE), "figs", "granada_check.png")); A = ap.parse_args()

def gra(work):
    bf = os.path.join(work, "v2.gf81_x86"); mp = open(os.path.join(bf, "v2.map"), encoding="latin-1").read(); order = []
    for x in re.findall(r'Path="Main.0..(RES_Plant.\d+.):', mp):
        if x not in order: order.append(x)
    fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read())
    cl = [[v.strip() for v in a.split(",")] for a in re.findall(r"CALL RES_PlantDyn.(.*?).\s*\n", fs, flags=re.S)]
    return next((i, v) for i, v in zip(order, cl) if "Granada" in v[2])

def path(name, spec):
    b1, b2, w1, w2 = spec.split(","); (i1, _), (i2, v) = gra(w1), gra(w2)
    vt1, tt1, trel = float(v[14]), float(v[15]), float(v[28]); R, D, T, G = [], [], [], []
    for rec, ins in ((b1, i1), (b2, i2)):
        t, c = load(rec, "v2"); r = t - 12; m = r > (R[-1][-1] if R else -1e9)
        n = min(len(t), *(len(c[f"V_GRA_TS[{j}]"]) for j in (1, 2, 3)), len(c[ins + ":VDF"]))
        q = pmu(t[:n], *(np.asarray(c[f"V_GRA_TS[{j}]"])[:n] for j in (1, 2, 3)), cycles=3)
        R.append(r[:n][m[:n]]); D.append(np.asarray(c[ins + ":VDF"])[:n][m[:n]]); T.append(np.asarray(c[ins + ":TRIP"])[:n][m[:n]])
        G.append((q["t"] - 12, q["V"]))
    seam = abs(D[1][:20].mean() - D[0][-20:].mean())
    r, vdf, tr = map(np.concatenate, (R, D, T)); dt = np.diff(r, prepend=r[0] - 1e-3)
    vmf = np.empty_like(vdf); vmf[0] = vdf[0]
    for k in range(1, len(vdf)): vmf[k] = vmf[k - 1] + (vdf[k] - vmf[k - 1]) * min(1.0, dt[k] / trel)
    rt = r[np.argmax(tr > 0.5)] if (tr > 0.5).any() else None
    w = max(1, int(round(2.0 / np.median(dt)))); slow = np.convolve(vmf, np.ones(w), mode="same") / np.convolve(np.ones_like(vmf), np.ones(w), mode="same")
    gr = np.concatenate([g[0] for g in G]); gv = np.concatenate([g[1] for g in G])
    return dict(name=name, r=r, vmf=vmf, slow=slow, vt1=vt1, tt1=tt1, trel=trel, trip=rt, seam=seam, gr=gr, gv=gv)

P = [path(*s.split("=", 1)) for s in A.runs]
fig, ax = plt.subplots(3, 1, figsize=(11, 11)); col = ["#c0392b", "#16a085", "#2c3e70", "#8e44ad"]
for p, cl in zip(P, col):
    m = (p["r"] > 45) & (p["r"] < 61); x = p["r"][m]
    ax[0].plot(x, p["vmf"][m] * 400, color=cl, lw=0.8, label=f"{p['name']}: relay input VMF (trip r {p['trip']:.2f})" if p["trip"] else f"{p['name']}: VMF (no trip)")
    ax[0].plot(x, p["slow"][m] * 400, color=cl, lw=2, ls="--", alpha=0.7)
    if p["trip"]: ax[0].axvline(p["trip"], color=cl, ls=":")
    g = (p["gr"] > 45) & (p["gr"] < 61); ax[1].plot(p["gr"][g], p["gv"][g], color=cl, lw=0.9, label=p["name"])
    k = np.searchsorted(p["r"], (p["trip"] or 1e9) - p["tt1"]); hi = p["vmf"][min(k, len(p["r"]) - 1)] > p["vt1"]
    sl = p["slow"][min(k, len(p["r"]) - 1)] > p["vt1"]
    print(f"{p['name']}: Vt1 {p['vt1']:.4f} pu ({p['vt1'] * 400:.1f} kV), Tt1 {p['tt1']}, Trel {p['trel']}, seam {p['seam']:.4f} pu; "
          f"trip r {p['trip']}; " + " ".join(f"r{x}: VMF {np.interp(x, p['r'], p['vmf']) * 400:.1f}/mean {np.interp(x, p['r'], p['slow']) * 400:.1f}" for x in (50, 53, 55, 56, 57, 58))
          )
ax[0].axhline(P[0]["vt1"] * 400, color="k", lw=1, label=f"threshold Vt1 {P[0]['vt1'] * 400:.1f} kV (held {P[0]['tt1']} s)")
ax[0].set_ylabel("Granada relay input [kV]  (dashed: 2 s mean)"); ax[0].legend(fontsize=8); ax[0].grid(alpha=.3)
ax[1].set_ylabel("GRA_TS 400 kV RMS [kV]"); ax[1].legend(fontsize=8); ax[1].grid(alpha=.3); ax[1].set_xlabel("report time r [s]")
if A.diverge:
    ref, recs = A.diverge.split("=", 1); t0, c0 = load(ref, "v2"); x0 = np.asarray(c0["V_GRA_TS[1]"])
    for rec, cl in zip(recs.split(","), col[1:]):
        t1, c1 = load(rec, "v2"); x1 = np.asarray(c1["V_GRA_TS[1]"]); n = min(len(x0), len(x1))
        d = np.abs(x1[:n] - x0[:n]); w = max(1, int(round(0.02 / np.median(np.diff(t0[:n])))))
        env = np.array([d[k:k + w].max() for k in range(0, n - w, w)]); te = t0[:n][::w][:len(env)]
        ax[2].semilogy(te, np.maximum(env, 1e-18), color=cl, label=os.path.basename(rec.rstrip("/\\")))
        nz = np.flatnonzero(d > 0); print(f"divergence {os.path.basename(rec)}: first nonzero t {t0[nz[0]]:.5f} s" if len(nz) else "identical")
        for lv in (1e-9, 1e-6, 1e-3, 1.0):
            z = np.flatnonzero(env > lv); print(f"   > {lv:g} kV from t {te[z[0]]:.3f} s" if len(z) else f"   never > {lv:g} kV")
    ax[2].set_ylabel("|dV_GRA_TS phase a| vs best [kV], 20 ms max"); ax[2].set_xlabel("simulation time t [s] (stage A)")
    ax[2].legend(fontsize=8); ax[2].grid(alpha=.3, which="both")
fig.tight_layout(); fig.savefig(A.out, dpi=110); print(A.out)
