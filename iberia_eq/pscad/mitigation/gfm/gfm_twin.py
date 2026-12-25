r"""Grid-forming plant (RES_GFM) for the RMS models, checked against the PSCAD gate A records.

usage: python -X utf8 iberia_eq/pscad/mitigation/gfm/gfm_twin.py [--root C:/PSCAD_work/claude-main/gfm] [--fig out.png] [--dt 0.001]
Gfm.src(): Norton source (current, admittance) in pu of the plant for the network solution; Gfm.step(v, dt): states after it.
Same control and values as v2:gfmctl (make_resgfm.py); not modelled: bridge, filter, inner current loop, 2 ms voltage filter.
"""
import argparse, cmath, math, os, sys
import numpy as np
W0 = 2 * math.pi * 50
class Gfm:
    def __init__(s, v, i, pav, MP=0.02, TW=0.1, NQ=0.05, TQ=0.05, Rv=0.06, Xv=0.30, Imax=1.1, KIC=0.2, KPC=0.01, FCAP=0.12):
        s.__dict__.update(MP=MP, TW=TW, NQ=NQ, TQ=TQ, Z=complex(Rv, Xv), Imax=Imax, KIC=KIC, KPC=KPC, FCAP=FCAP, pav=pav)
        e = v + s.Z * i; s.E0, s.d = abs(e), cmath.phase(e); s.q0 = s.qf = (v * i.conjugate()).imag; s.dw = s.cn = s.cp = 0.0; s.k = 1.0; s.f = 0.0
    def e(s): return (s.E0 + s.NQ * (s.q0 - s.qf)) * cmath.exp(1j * s.d)
    def src(s): return s.k * s.e() / s.Z, s.k / s.Z                                  # limiter: whole vector scaled, k from the last solution
    def lim(s, v): s.k = min(1.0, s.Imax / max(abs((s.e() - v) / s.Z), 1e-9)); return s.k
    def step(s, v, dt):
        iu = (s.e() - v) / s.Z; s.lim(v); i = s.k * iu; pu = (v * iu.conjugate()).real; q = (v * i.conjugate()).imag; x = pu - s.pav
        s.dw += dt / s.TW * (s.MP * (s.pav * min(1.0, abs(v) / 0.9) - pu) - s.dw)
        if x > 0 or s.cn < 0: s.cn = min(0.0, max(-s.FCAP, s.cn - dt * s.KIC * x))
        if pu < 0 or s.cp > 0: s.cp = max(0.0, min(s.FCAP, s.cp - dt * s.KIC * pu))
        s.f = s.dw + s.cn + s.cp; s.d += W0 * dt * (s.f - s.KPC * max(0.0, x) + s.KPC * max(0.0, -pu)); s.qf += dt / s.TQ * (q - s.qf)
        return i
def bench(kind, x, T, dt, scr=5.0, flo=47.0, fhi=52.0, load=0.0, dur=0.0, p=0.9, q=-0.4185, **kw):
    zg = complex(0.1, 1) / math.hypot(1, 0.1) / scr; v = 1.0 + 0j; i = complex(p, q).conjugate(); yl = load * p; vg0 = v - zg * (i - yl * v)
    g = Gfm(v, i, p, **kw); th = 0.0; out = []
    for n in range(int(round(T / dt))):
        t = n * dt; ev = t >= 2.0; vg, yg = vg0, 1 / zg
        if ev:
            if kind == 1: vg = vg0 * (1 + x)
            if kind == 2: vg = vg0 * cmath.exp(1j * math.radians(x))
            if kind == 3: th += 2 * math.pi * (min(fhi, max(flo, 50 + x * (t - 2))) - 50) * dt; vg = vg0 * cmath.exp(1j * th)
            if kind == 4: yg = 0.0
            if kind in (5, 6) and t < 2 + dur: vg = vg0 * x
        for _ in range(12):                                                          # limiter and network solved together
            J, Y = g.src(); v = (J + yg * vg) / (Y + yg + yl); k0 = g.k; g.lim(v)
            if abs(g.k - k0) < 1e-6: break
            g.k = 0.5 * (g.k + k0)
        i = g.step(v, dt); s = v * i.conjugate(); out.append((t, s.real, s.imag, abs(v), 50 * (1 + g.f), abs(i)))
    return np.array(out).T
CASES = {"A2p05": (1, .05, {}), "A2m05": (1, -.05, {}), "A2p10": (1, .10, {}), "A2m10": (1, -.10, {}), "A2p15": (1, .15, {}), "A3p10": (2, 10, {}), "A3m10": (2, -10, {}), "A3p30": (2, 30, {}),
         "A3m30": (2, -30, {}), "A4p1": (3, 1, {}), "A4m1": (3, -1, dict(flo=49.0)), "A4m2": (3, -2, dict(flo=48.0)), "A5l08": (4, 0, dict(load=.8)), "A5l10": (4, 0, dict(load=1.0)),
         "A7z0": (5, 0.0, dict(dur=.15)), "A7z03": (5, .3, dict(dur=.15)), "A8v110": (6, 1.1, dict(dur=5.0)), "A8v120": (6, 1.2, dict(dur=5.0))}
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--root", default="C:/PSCAD_work/claude-main/gfm"); ap.add_argument("--fig"); ap.add_argument("--dt", type=float, default=0.001); a = ap.parse_args()
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); from legacy_out import load; R = {}
    print("case     largest difference after 40 ms (20 ms means)  dP     dQ     dV    df mHz | rms dP   dQ     dV    df mHz | worst df at")
    for cs, (k, x, kw) in CASES.items():
        try: t, c = load(f"{a.root}/{cs}_gfm/gfmb.gf81_x86", "gfmb")
        except Exception as e: print(f"{cs:8s} no record ({type(e).__name__})"); continue
        g = lambda n: np.asarray(c["RES_GFM(0):" + n], float); tr = lambda y: np.convolve(np.pad(y, (199, 0), mode="edge"), np.ones(200) / 200, "valid")
        if t[-1] < 2.5: print(f"{cs:8s} incomplete"); continue
        rec = [tr(g("VD") * g("ID") + g("VQ") * g("IQ")), tr(g("VD") * g("IQ") - g("VQ") * g("ID")), tr(np.hypot(g("VD"), g("VQ"))), 50 * (1 + g("GF_DF"))]
        m = bench(k, x, t[-1], a.dt, **kw); n = max(1, int(round(.02 / a.dt))); mt = lambda y: np.convolve(np.pad(y, (n - 1, 0), mode="edge"), np.ones(n) / n, "valid"); mod = [mt(m[1]), mt(m[2]), mt(m[3]), m[4]]
        w = (m[0] > 2.04) & (m[0] < t[-1] - .03); D = [y[w] - np.interp(m[0][w], t, r) for y, r in zip(mod, rec)]; b = [np.abs(d).max() for d in D]; s = [np.sqrt((d ** 2).mean()) for d in D]; R[cs] = (t, rec, m[0], mod)
        print(f"{cs:8s} {'':41s} {b[0]:6.3f} {b[1]:6.3f} {b[2]:6.3f} {b[3] * 1e3:6.0f} | {s[0]:6.3f} {s[1]:6.3f} {s[2]:6.3f} {s[3] * 1e3:6.0f} | {m[0][w][np.abs(D[3]).argmax()]:.2f}")
    if a.fig:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        plt.rcParams.update({"font.family": "serif", "font.size": 9}); S = [x for x in ("A2p05", "A3m10", "A4m1", "A5l08", "A7z0") if x in R]; F, Ax = plt.subplots(4, len(S), figsize=(2.9 * len(S), 8), sharex="col", squeeze=False)
        for j, cs in enumerate(S):
            t, rec, tm, mod = R[cs]; Ax[0, j].set_title(cs)
            for q, l in enumerate(("P (p.u.)", "Q (p.u.)", "V (p.u.)", "Internal frequency (Hz)")):
                h = Ax[q, j]; u = (t > 1.9) & (t < t[-1] - .03); um = (tm > 1.9) & (tm < t[-1] - .03); h.plot(t[u], rec[q][u], color="#c0392b", lw=1.6, label="PSCAD"); h.plot(tm[um], mod[q][um], "k--", lw=1, label="Offline model"); h.grid(alpha=.3)
                if j == 0: h.set_ylabel(l)
            Ax[3, j].set_xlabel("Time (s)")
        Ax[0, 0].legend(fontsize=7.5); F.tight_layout(); F.savefig(a.fig, dpi=130)
