r"""Small-signal modes of the RMS model at its settled state (S30 sec 32): eigenvalues, damping, participation.

usage: python iberia_eq\rms\rms_modes.py C:\PSCAD_work\v4b [--tset 20] [--set k=v ...] [--fmax 3] [--out modes_v4b.txt]
Runs the cold settle to --tset (rms_sim.Sim, all controls live after 7 s), then linearises f(x) = dx/dt with the network
solved algebraically (central differences, step 1e-6 on each state), and prints the modes with 0.05 < f < fmax Hz:
frequency, damping ratio, and the units with the largest speed participation (normalised participation factors of the
w states, with the sign of the right-eigenvector speed component relative to the largest = mode shape).
The France source is an infinite bus in the v2 case, so there is no zero (common-mode) eigenvalue.
"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from case_v2 import load_case
from rms_sim import Sim, parse_event


def linearise(sm, x0, V0, t):
    keys = list(x0.keys()); sizes = [len(x0[k]) for k in keys]
    pack = lambda x: np.concatenate([x[k] for k in keys])
    def unpack(v):
        out, i = {}, 0
        for k, n in zip(keys, sizes): out[k] = v[i:i + n].copy(); i += n
        return out
    def f(v):
        x = unpack(v); V = sm.network(x, t, V0); return pack(sm.deriv(x, t, V))
    v0 = pack(x0); n = len(v0); A = np.zeros((n, n)); h = 1e-6
    f0 = f(v0)
    for j in range(n):
        e = np.zeros(n); e[j] = h; A[:, j] = (f(v0 + e) - f(v0 - e)) / (2 * h)
    names = [f"{k}[{i}]" for k, nn in zip(keys, sizes) for i in range(nn)]
    return A, names, float(np.max(np.abs(f0)))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("work"); ap.add_argument("--tset", type=float, default=20.0)
    ap.add_argument("--set", nargs="*", default=[]); ap.add_argument("--event", nargs="*", default=[])
    ap.add_argument("--fmax", type=float, default=3.0); ap.add_argument("--out")
    ap.add_argument("--ce", nargs="*")                               # CE equivalent (ce_equiv.add_ce keyword=value ...)
    ap.add_argument("--hscale", type=float, default=1.0)
    ap.add_argument("--design", default="v4")                         # v5: iberia_eq/V5_DYNAMICS_DESIGN.md via design.py
    ap.add_argument("--eq", choices=("run", "locked"), default="run")  # locked: design.locked_equilibrium (exact equilibrium, sec 44)
    ap.add_argument("--pssp", nargs="*", default=[])                  # PSS parameters for the design's PSS units: key=value
    ap.add_argument("--pssunits", nargs="*")                          # override the design's PSS unit list (sec 45 fit)
    ap.add_argument("--ceset", nargs="*", default=[])
    ap.add_argument("--uset", nargs="*", default=[])
    ap.add_argument("--nq1", action="store_true")                     # one q-axis damper winding (PSCAD sync_machine Nqaxw = 1): Xq' = Xq, 5th order (S31 sec 19)
    ap.add_argument("--res-cc", action="store_true")                  # after the design: RES constant current (RES_PL off, KPOD as designed; S31 sec 18)
    ap.add_argument("--kpod", type=float, default=0.4)
    ap.add_argument("--rescp", action="store_true")
    ap.add_argument("--respl", action="store_true")                   # RES power loop with current lag (S30 sec 41)
    ap.add_argument("--rtc", type=float, default=0.02); ap.add_argument("--rtvdf", type=float, default=0.008); ap.add_argument("--resqi", action="store_true")
    ap.add_argument("--kpf", type=float, default=0.0); ap.add_argument("--kqf", type=float, default=0.0)   # load frequency exponents (sec 42)   # power-loop lags (sec 41)                   # RES constant power instead of constant current (test)                # RES power-feedback gain (rms_sim KPOD; S30 sec 40)                  # per unit: name=key=value (e.g. "G6 SW CCGT=Kpss=20")                # overrides on the CE machines only (S30 sec 35 damping fit)
    a = ap.parse_args()
    C = load_case(a.work); over = {kv.split("=")[0]: float(kv.split("=")[1]) for kv in a.set}
    from design import apply_design_case, apply_design
    apply_design_case(C, a.design)
    if a.ce is not None:
        from ce_equiv import add_ce
        add_ce(C, **{kv.split("=")[0]: float(kv.split("=")[1]) for kv in a.ce})
    if a.hscale != 1.0:                                              # [FR] Table 4-15: inertia of the Spanish SGs x 2 / x 3
        for u in C["units"]:
            if u["kind"] in ("unit", "pump") and u["bus"] not in ("PT-N", "PT-S", "PS-PT") and u["name"] != "Morocco": u["H"] *= a.hscale
    for k_, v_ in over.items():                                      # overrides on the Iberian units only (not the CE machines)
        for u in C["units"]:
            if u["kind"] != "ce": u[k_] = v_
    for nkv in a.uset:
        nm, k_, v_ = nkv.split("=")
        for u in C["units"]:
            if u["name"] == nm: u[k_] = float(v_)
    for kv in a.ceset:
        for u in C["units"]:
            if u["kind"] == "ce": u[kv.split("=")[0]] = float(kv.split("=")[1])
    sm = Sim(C, 0.001, None); sm.KPOD = a.kpod; sm.RES_CP = a.rescp; sm.RES_PL = a.respl; sm.TC = a.rtc; sm.TVDF = a.rtvdf; sm.RES_QI = a.resqi; sm.LOAD_KPF = a.kpf; sm.LOAD_KQF = a.kqf; apply_design(sm, a.design); sm.events = [parse_event(e) for e in a.event]
    if a.res_cc: sm.RES_PL = False
    if a.nq1: sm.Xq1 = sm.Xq.copy()
    if a.pssp:
        from design import params as dparams
        Ui = [u["name"] for u in C["units"]]
        for nm in (a.pssunits or dparams(a.design)["pss"]["units"]):
            for kv in a.pssp: getattr(sm, kv.split("=")[0])[Ui.index(nm)] = float(kv.split("=")[1])
    if a.eq == "locked":
        from design import locked_equilibrium
        sm.xf, sm.Vf, sm.tf = locked_equilibrium(sm, a.tset)
    else:
        sm.run(a.tset)
    A, names, res = linearise(sm, sm.xf, sm.Vf, sm.tf)
    lam, R = np.linalg.eig(A); L = np.linalg.inv(R)
    U = [u["name"] for u in C["units"]]
    iw = [i for i, nm in enumerate(names) if nm.startswith("w[")]
    lines = [f"{C['tag']}: {len(names)} states, max |dx/dt| at the operating point {res:.2e} (settled if small); overrides {over}"]
    fr = np.abs(lam.imag) / (2 * np.pi); order = np.argsort(fr)
    unstable = [l for l in lam if l.real > 1e-6]
    lines.append(f"eigenvalues with positive real part: {len(unstable)}" + (" " + ", ".join(f"{l.real:+.4f}{l.imag:+.3f}j" for l in unstable[:6]) if unstable else ""))
    lines.append("   f [Hz]   damping [%]   sigma [1/s]   speed participation (unit: share, shape sign)")
    for k in order:
        l = lam[k]
        if l.imag <= 0 or not (0.05 < fr[k] < a.fmax): continue
        pf = np.abs(R[:, k] * L[k, :]); pw = pf[iw]; tot = pf.sum()
        if pw.sum() < 0.1 * tot: continue                                # keep electromechanical modes (speed participation >= 10 %)
        sh = R[iw, k]; ref = sh[np.argmax(np.abs(sh))]; sg = np.sign((sh / ref).real)
        top = np.argsort(-pw)[:5]
        z = -l.real / abs(l) * 100
        lines.append(f"   {fr[k]:6.3f}   {z:8.2f}      {l.real:+8.4f}     " +
                     ", ".join(f"{U[int(names[iw[i]][2:-1])]}: {pw[i] / pw.sum():.2f} {'+' if sg[i] > 0 else '-'}" for i in top))
    if unstable:                                                         # S31 sec 22: every unstable eigenvalue with its top states
        lines.append("unstable eigenvalues, top state participations (state[unit index] = unit name):")
        def sname(nm):
            k_, i_ = nm[:-1].split("[") if nm.endswith("]") else (nm, None)
            return f"{k_}[{U[int(i_)]}]" if i_ is not None and k_ not in ("VF", "THF", "VDFr", "IDs", "PL") and int(i_) < len(U) else nm
        for k in np.argsort(-lam.real):
            l = lam[k]
            if l.real <= 1e-6 or l.imag < 0: continue
            pf = np.abs(R[:, k] * L[k, :]); pf = pf / pf.sum(); top = np.argsort(-pf)[:6]
            lines.append(f"   {l.real:+.4f}{l.imag:+.3f}j ({abs(l.imag) / 2 / np.pi:.3f} Hz): " + ", ".join(f"{sname(names[i])} {pf[i]:.2f}" for i in top))
    txt = "\n".join(lines); print(txt)
    open(a.out or os.path.join(HERE, f"modes_{C['tag']}.txt"), "w", encoding="utf-8").write(txt + "\n")
