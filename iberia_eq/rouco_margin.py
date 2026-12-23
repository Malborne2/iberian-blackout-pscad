r"""Static overvoltage margin vs Rouco, Lobato and Echavarren (IIT-25-412I, Oct 2025, sec 6; SOURCES sec 23). Validation only, no retune.
Solved pre-event net = the source of the PSCAD v2 build (cal_s29/base_vk3_net.p, DUMP_NET of the accepted S29 state; build_v2.py).
RES in Andalusia + Extremadura (RES GRA, WAN, BAD, CAC + RESTS WAN, RESTS BAD; SCE optional) cut pro rata at fixed Q/P in steps,
no relays, no taps, loads as in the net (constant P/Q), lost MW picked up by the slack (France ext_grid; Morocco gen P fixed).
Cases: (a) Spanish/Portuguese synchronous units with absorption limit Qmin = min(Q_base, -k Sn) [inf, typical capability], Qmax +0.6 Sn;
(b) no limits. Carmona proxy = WAN (Guillena zone; the PSCAD CAR bus hangs off WAN).
usage: python iberia_eq\rouco_margin.py [--ks 0.3,0.5] [--step 50] [--max 3000] [--fig figs\rouco_margin.png]
"""
import argparse, os, copy, warnings
import numpy as np, pandapower as pp
warnings.filterwarnings("ignore")
ap = argparse.ArgumentParser(); ap.add_argument("--ks", default="0.3,0.5"); ap.add_argument("--step", type=float, default=50)
ap.add_argument("--max", type=float, default=3000); ap.add_argument("--fig", default=os.path.join("figs", "rouco_margin.png")); a = ap.parse_args()
HERE = os.path.dirname(os.path.abspath(__file__)); base = pp.from_pickle(os.path.join(HERE, "cal_s29", "base_vk3_net.p"))
HUBS = ["WAN", "GRA", "BAD", "CAC", "SCE", "BAD-TS", "WAN-TS"]; SOUTH = ["GRA", "WAN", "BAD", "CAC", "WAN-TS", "BAD-TS"]
SYNC = [n for n in base.gen.name if n != "Morocco"]
def sweep(lim, sce, k=0.3):
    net = copy.deepcopy(base); bn = net.bus.name
    zones = SOUTH + (["SCE"] if sce else [])
    idx = [i for i in net.sgen.index if net.sgen.at[i, "name"].startswith("RES") and bn[net.sgen.at[i, "bus"]] in zones]
    p0 = net.sgen.loc[idx, "p_mw"].copy(); q0 = net.sgen.loc[idx, "q_mvar"].copy(); P = p0.sum()
    qmin = {}
    if lim:
        for i in net.gen.index:
            if net.gen.at[i, "name"] in SYNC: qmin[i] = min(base.res_gen.at[i, "q_mvar"], -k * net.gen.at[i, "sn_mva"])
    pq = {}                                   # gen index -> sgen index that replaces it at its absorption limit (explicit PV <-> PQ switching)
    out = []
    for d in np.arange(0, a.max + 1e-6, a.step):
        f = max(0.0, 1 - d / P); net.sgen.loc[idx, "p_mw"] = p0 * f; net.sgen.loc[idx, "q_mvar"] = q0 * f; ok = True
        for _ in range(60):
            try: pp.runpp(net, init="results", max_iteration=50)
            except Exception:
                try: pp.runpp(net, init="flat", max_iteration=100)
                except Exception: ok = False; break
            new = [i for i in qmin if i not in pq and net.res_gen.at[i, "q_mvar"] < qmin[i] - 0.5]
            back = [i for i in list(pq) if net.res_bus.at[net.gen.at[i, "bus"], "vm_pu"] < net.gen.at[i, "vm_pu"] - 1e-4]   # PQ -> PV when V below set-point
            if back: back = [min(back, key=lambda i: net.res_bus.at[net.gen.at[i, "bus"], "vm_pu"] - net.gen.at[i, "vm_pu"])]   # one switch per pass
            for i in back: net.gen.at[i, "in_service"] = True; net.sgen.drop(pq.pop(i), inplace=True)
            if not new and not back: break
            if back: continue
            new = [min(new, key=lambda i: net.res_gen.at[i, "q_mvar"] - qmin[i])]
            for i in new:
                net.gen.at[i, "in_service"] = False
                pq[i] = pp.create_sgen(net, net.gen.at[i, "bus"], p_mw=net.gen.at[i, "p_mw"], q_mvar=qmin[i], name="UEL " + net.gen.at[i, "name"])
        if not ok: print(f"   no convergence at {d:.0f} MW"); break
        out.append((d, *[net.res_bus.vm_pu[bn == h].iloc[0] for h in HUBS], net.res_ext_grid.p_mw.sum(), len(pq)))
    return np.array(out), P
def cross(d, v, x):
    i = np.where(v >= x)[0]
    return np.nan if not len(i) else (d[0] if i[0] == 0 else np.interp(x, v[i[0] - 1:i[0] + 1], d[i[0] - 1:i[0] + 1]))
R = {}
for k in [float(x) for x in a.ks.split(",")] + [None]:
    for sce in (False, True):
        key = (f"a Qmin -{k} Sn" if k else "b no limits") + (" +SCE" if sce else ""); r, P = sweep(k is not None, sce, k or 0); R[key] = r; d = r[:, 0]; v = r[:, 1]
        dv = np.diff(v) * 400; knee = d[1:][np.argmax(dv > 3 * dv[0])] if (dv > 3 * dv[0]).any() else float("nan")   # 3x the initial kV per step
        print(f"{key}: RES pool {P:.0f} MW, solved to {d[-1]:.0f} MW (France slack {r[0, -2]:+.0f} -> {r[-1, -2]:+.0f} MW); initial slope {dv[0] / a.step * 1000:.1f} kV/GW;"
              f" knee (slope x3) {knee:.0f} MW; WAN max {v.max() * 400:.0f} kV at {d[np.argmax(v)]:.0f} MW; first MW at 1.10 / 1.15 / 1.20 pu:"
              + " / ".join(f"{cross(d, r[:, 1 + j], x):.0f}" for j in [0] for x in (1.10, 1.15, 1.20)))
        print("   hubs at the knee-1 step (kV): " + " ".join(f"{h} {r[max(0, np.searchsorted(d, knee) - 1), 1 + j] * 400:.0f}" for j, h in enumerate(HUBS)) if knee == knee else "")
        print("   hubs max (kV): " + " ".join(f"{h} {r[:, 1 + j].max() * 400:.0f}" for j, h in enumerate(HUBS)))
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
fig, ax = plt.subplots(1, 2, figsize=(12, 4.8))
for key in R:
    ax[0].plot(R[key][:, 0], R[key][:, 1] * 400, "--" if "SCE" in key else "-", marker="." if "SCE" not in key else None, label=key)
for x in ax:
    x.plot([1268], [480], "r*", ms=14, label="Rouco et al.: Carmona 1268 MW at 1.2 pu"); x.axvspan(1213, 1625, color="r", alpha=0.08, label="their 400 kV nodes 1213-1625 MW")
    [x.axhline(400 * y, color="k", lw=0.5) for y in (1.1, 1.15, 1.2)]; x.axvline(1000, color="grey", lw=0.6, ls=":"); x.set_xlabel("RES lost in Andalusia + Extremadura, MW"); x.set_ylabel("kV")
ax[0].set_title("WAN (Carmona proxy); points stop at the last converged load flow"); ax[0].legend(fontsize=6.5)
key = [k for k in R if "0.5" in k and "SCE" not in k][0]; r = R[key]
for j, h in enumerate(HUBS): ax[1].plot(r[:, 0], r[:, 1 + j] * 400, label=h)
ax[1].set_title(f"southern hubs, {key}"); ax[1].legend(fontsize=7)
plt.tight_layout(); os.makedirs(os.path.dirname(os.path.join(HERE, a.fig)), exist_ok=True); plt.savefig(os.path.join(HERE, a.fig), dpi=110); print("figure", os.path.join(HERE, a.fig))
