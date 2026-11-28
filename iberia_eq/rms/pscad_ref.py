r"""PSCAD reference quantities of a v2 settle for the RMS comparison (S30 sec 31).

usage (module): from pscad_ref import ref; R = ref("v4b_settle")  -> dict of 0.05 s bin series
usage (cli):    python iberia_eq\rms\pscad_ref.py v4b_settle [t0 t1 ...]   (prints windows)
Series (0.05 s bins): t, V (kV, PMU |V| per bus, channel names V_<bus>), Ptie/Qtie (BRKFR, MW/Mvar), per SyncUnit P, Q
(MW/Mvar, named via map_instances with the run's .infx), w (pu), RES P / Q absorbed (VD/VQ/ID/IQ, cal_pre convention).
Cached as iberia_eq/rms/ref_<tag>.npz (the PSCAD outputs may be deleted later).
"""
import os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); PSC = os.path.join(HERE, "..", "pscad"); sys.path.insert(0, PSC)


def ref(tag, dtb=0.05):
    cache = os.path.join(HERE, f"ref_{tag}.npz")
    if os.path.exists(cache): return dict(np.load(cache, allow_pickle=True))
    from legacy_out import load
    from pmu import pmu
    from map_instances import instance_map
    rd = os.path.join(r"C:\PSCAD_work\v2_runs", tag); t, c = load(rd, "v2")
    wk = next(ln.split(":", 1)[1].strip() for ln in open(os.path.join(rd, "run.log"), errors="replace") if ln.startswith("work:"))
    M = instance_map(os.path.join(wk, "v2.gf81_x86"), os.path.join(PSC, f"build_{os.path.basename(wk)}.out"), os.path.join(rd, "v2.infx"))
    e = np.arange(0.0, t[-1] - dtb + 1e-9, dtb); tb = e + dtb / 2
    def B(x, tt=t): return np.array([x[(tt >= a) & (tt < a + dtb)].mean() for a in e])
    buses, V = [], []
    for ch in c:
        m = re.match(r"V_(.+)\[1\]$", ch)
        if m:
            r = pmu(t, *(c[f"V_{m.group(1)}[{j}]"] for j in (1, 2, 3))); buses.append(m.group(1)); V.append(B(r["V"], r["t"]))
    un, P, Q, W = [], [], [], []
    for k, d in M.items():
        if k.startswith("SyncUnit") and f"{k}:POUT" in c:
            un.append(d.get("name", k)); P.append(B(c[f"{k}:POUT"] * d["Sbase"])); Q.append(B(c[f"{k}:QOUT"] * d["Sbase"])); W.append(B(c[f"{k}:Wspd"] / (100 * np.pi)))
    rn, RP, RQ = [], [], []
    for k, d in M.items():
        if k.startswith("RES_Plant") and f"{k}:ID" in c:
            vd, vq, i_d, i_q = (c[f"{k}:{x}"] for x in ("VD", "VQ", "ID", "IQ"))
            rn.append(d.get("name", k)); RP.append(B((vd * i_d + vq * i_q) * d["Sbase"])); RQ.append(B((vq * i_d - vd * i_q) * d["Sbase"]))
    R = dict(t=tb, buses=np.array(buses), V=np.array(V).T, Ptie=B(c["PFR"]), Qtie=B(c["QFR"]), units=np.array(un), P=np.array(P).T,
             Q=np.array(Q).T, w=np.array(W).T, res=np.array(rn), Pres=np.array(RP).T, Qres=np.array(RQ).T)
    np.savez_compressed(cache, **R); return R


if __name__ == "__main__":
    R = ref(sys.argv[1]); ts = [float(x) for x in sys.argv[2:]] or [1.0, 1.9, 2.5, 4.9, 10.0, 17.0]
    for tt in ts:
        i = np.searchsorted(R["t"], tt)
        print(f"t {R['t'][i]:.3f}: machines P {R['P'][i].sum():7.0f} Q {R['Q'][i].sum():+7.0f}; tie {R['Ptie'][i]:+5.0f}/{R['Qtie'][i]:+5.0f}; "
              f"RES P {R['Pres'][i].sum():6.0f} Q abs {R['Qres'][i].sum():+6.0f}; V " + " ".join(f"{b}:{v:.1f}" for b, v in zip(R['buses'], R['V'][i])))
