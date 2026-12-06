r"""Time traces of the pre-event calibration settles (S30 sec 28): when does the voltage offset appear, and what holds it?

usage: python iberia_eq\pscad\cal_pre_trace.py v4a_settle v4b_settle v4c_settle v4d_settle [--net iberia_eq\cal_s29\base_vk3_net.p]
Per run, in 0.5 s bins over the whole run:
  - mean (PSCAD - load flow) of the Spanish 400 kV buses (same bus set as cal_pre.py) and the worst bus;
  - sum of machine Q (SyncUnit QOUT x Sbase) and of RES Q (VQ*ID - VD*IQ, x Sbase, > 0 = absorbed);
  - France tie P (PFR, 20 ms mean).
Prints the values at 4.5-5 s (just before QH/VH are sampled at 5 s), 9.5-10 s and the last bin, and writes
figs/cal_pre_trace_<firsttag>.png. Instance -> unit Sbase from map_instances (with the run's .infx).
"""
import argparse, os, re, sys
import numpy as np
import pandapower as pp
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu
from map_instances import instance_map

ap = argparse.ArgumentParser(); ap.add_argument("tags", nargs="+"); ap.add_argument("--net", default=os.path.join(HERE, "..", "cal_s29", "base_vk3_net.p"))
a = ap.parse_args()
net = pp.from_pickle(a.net); key = lambda b: b.replace("-", "_").replace(" ", "_")
VLF = {key(n): 400.0 * v for n, v in zip(net.bus.name, net.res_bus.vm_pu)}
SKIP = {"PT_N", "PT_S", "PS_PT", "FR"}
fig, ax = plt.subplots(4, 1, figsize=(11, 12), sharex=True)
for tg in a.tags:
    rd = os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), tg); t, c = load(rd, "v2")
    wk = next(ln.split(":", 1)[1].strip() for ln in open(os.path.join(rd, "run.log"), errors="replace") if ln.startswith("work:"))
    M = instance_map(os.path.join(wk, "v2.gf81_x86"), os.path.join(HERE, f"build_{os.path.basename(wk)}.out"), os.path.join(rd, "v2.infx"))
    edges = np.arange(0.5, t[-1] + 1e-9, 0.5); tb = edges[:-1] + 0.25
    def binned(x, tt=t): return np.array([x[(tt >= e0) & (tt < e0 + 0.5)].mean() for e0 in edges[:-1]])
    D = []
    for ch in c:
        m = re.match(r"V_(.+)\[1\]$", ch)
        if not m or m.group(1) not in VLF or m.group(1) in SKIP or m.group(1).startswith(("MA", "Morocco")): continue
        b = m.group(1); r = pmu(t, *(c[f"V_{b}[{j}]"] for j in (1, 2, 3))); D.append(binned(r["V"], r["t"]) - VLF[b])
    D = np.array(D)
    QM = sum(c[f"{k}:QOUT"] * d["Sbase"] for k, d in M.items() if k.startswith("SyncUnit") and f"{k}:QOUT" in c)
    QR = sum((c[f"{k}:VQ"] * c[f"{k}:ID"] - c[f"{k}:VD"] * c[f"{k}:IQ"]) * d["Sbase"] for k, d in M.items() if k.startswith("RES_Plant") and f"{k}:ID" in c)
    n = max(1, int(round(0.02 / (t[1] - t[0])))); P = np.convolve(c["PFR"], np.ones(n) / n, "same")
    qm, qr, pt = binned(QM), binned(QR), binned(P)
    for lab, i in (("4.5-5 s", np.searchsorted(tb, 4.75)), ("9.5-10 s", np.searchsorted(tb, 9.75)), ("last bin", len(tb) - 1)):
        print(f"{tg} {lab:9s}: ES dV mean {D[:, i].mean():+5.2f} max {D[:, i].max():+5.2f} kV; machines Q {qm[i]:+6.0f}, RES Q {qr[i]:+6.0f} Mvar; tie P {pt[i]:+5.0f} MW")
    W = np.array([c[k] for k in c if k.startswith("SyncUnit") and k.endswith(":Wspd")]) / (2 * np.pi)   # machine f [Hz]
    if len(W):   # frequency: fleet mean, inter-machine spread (p-p of max-min), swing p-p of the mean per 2 s window
        fm, sp = W.mean(0), W.max(0) - W.min(0)
        for w0 in np.arange(6.0, t[-1] - 1.999, 2.0):
            s_ = (t >= w0) & (t < w0 + 2.0)
            print(f"{tg} f {w0:4.0f}-{w0 + 2:2.0f} s: mean {fm[s_].mean():.4f} Hz, swing p-p {1e3 * np.ptp(fm[s_]):5.1f} mHz, "
                  f"max spread {1e3 * sp[s_].max():5.1f} mHz")
    ax[0].plot(tb, D.mean(0), label=tg); ax[0].plot(tb, D.max(0), ls=":", c=ax[0].lines[-1].get_color())
    ax[1].plot(tb, qm, label=tg); ax[2].plot(tb, qr, label=tg); ax[3].plot(tb, pt, label=tg)
for x_ in ax: x_.axvline(5, c="k", lw=.8, ls="--"); x_.grid(alpha=.3)
ax[0].axhspan(-2, 2, color="g", alpha=.1); ax[0].set_ylabel("ES 400 kV PSCAD - LF [kV]\n(solid mean, dotted max)"); ax[0].legend()
ax[0].set_title("pre-event settles: voltage offset, reactive balance, tie flow (dashed: QH/VH sample at 5 s)")
ax[1].axhline(-1709, c="k", ls=":"); ax[1].set_ylabel("machines Q [Mvar]\n(LF -1,709)")
ax[2].set_ylabel("RES Q absorbed [Mvar]"); ax[3].axhline(500, c="k", ls=":"); ax[3].set_ylabel("France tie P [MW]\n(report ~500)")
ax[3].set_xlabel("t [s]"); fig.tight_layout()
fp = os.path.join(HERE, "figs", f"cal_pre_trace_{a.tags[0]}.png"); fig.savefig(fp, dpi=110); print(fp)
