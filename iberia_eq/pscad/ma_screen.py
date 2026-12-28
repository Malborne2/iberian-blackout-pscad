"""Moroccan link and the Carmona dip, offline (RUNLOG sec 81, agent claude-paper): trips as recorded in the base run, sep_opt2 parameters plus any key of swing_free.py.
Prints the exchange error, the WAN voltage course and P / Q from Spain to Morocco at the Spanish shore (charging included). Report: about 200 A rms per circuit at r 79.9-80.2 (Fig 3-51), i.e. some 310 MVA for both; 364 Mvar into Spain at 12:30 (Fig 2-94).
BK=key=val,..: extra keys of the base run only (BK=cab=0.2: the fault that the PSCAD base contains).
usage: BASE=<run> MA=<r> D3=ws ma_screen.py "name:key=val,..." ..."""
import os, sys, numpy as np, curve_err as ce, sep_opt2 as so, swing_free as sf, swing_free_pred as p; from concurrent.futures import ProcessPoolExecutor
G = [79, 79.3, 79.5, 79.65, 79.8, 80, 80.2, 80.35, 80.5, 80.7, 81]
GV = np.arange(79, 81.2, .01); MV = np.interp(GV, ce.F7["t_sim_s"][ce.ov], ce.F7["Vmax_400kV"][ce.ov]); BASEW = None
def one(s):
    global BASEW
    if BASEW is None: f1 = sf.simulate; bk = {k: float(x) for k, x in (q.split('=') for q in os.environ.get('BK', '').split(',') if q)}; sf.simulate = lambda D, var, to: f1(D, {**var, **bk}, to); b = so.run(np.array(so.X0), 81.6); sf.simulate = f1; BASEW = np.interp(GV, b[:, 0], b[:, sf.COL.index("WAN")]), np.interp(so.gm, b[:, 0], b[:, 1]), np.interp(GV, *p.rec(so.RUN, "CAR")), np.interp(so.gm, *p.rec(so.RUN, "PFR"))
    n, kv = s.split(":", 1); v = {k: float(x) for k, x in (q.split("=") for q in kv.split(",") if q)}; z = np.array([v.pop(k, x) for k, x in zip(so.K, so.X0)]); f0 = sf.simulate
    if "mat" in v: v.update(ma1=49.5, ma2=49.35)
    sf.simulate = lambda D, var, to: f0(D, {**var, **v}, to)
    try: o = so.run(z, 81.6)
    finally: sf.simulate = f0
    if o is None or len(o) < 300: return n + " failed"
    c = lambda b: np.interp(G, o[:, 0], o[:, sf.COL.index(b)]); w = (o[:, 0] > 79) & (o[:, 0] < 81.2); W = o[w, sf.COL.index("WAN")]; e = np.sqrt(np.mean((np.interp(so.gm, o[:, 0], o[:, 1]) - so.M) ** 2)); C = BASEW[2] + np.interp(GV, o[:, 0], o[:, sf.COL.index("WAN")]) - BASEW[0]; C = np.convolve(C, np.ones(11) / 11, "same")[6:-6]; mv = MV[6:-6]; a = GV[6:-6] < 80.15; e2 = np.sqrt(np.mean((BASEW[3] + np.interp(so.gm, o[:, 0], o[:, 1]) - BASEW[1] - so.M) ** 2)); L = lambda x: " ".join(f"{y:6.0f}" for y in x)
    q = f"{n:16s} err model {e:5.0f}, base + change {e2:5.0f} | Carmona (base + change) first dip {C[a].min():.0f}, second {C[~a].min():.0f}, mean shortfall {np.maximum(mv - C, 0).mean():.1f} kV"
    return q if os.environ.get("SHORT") else q + f"\n   flow {L(c('PFR'))}\n   WAN  {L(c('WAN'))}\n   PMA  {L(c('PMA'))}\n   QMA  {L(c('QMA'))}"
if __name__ == "__main__":
    print("   r    " + " ".join(f"{x:6.2f}" for x in G))
    with ProcessPoolExecutor(4, initializer=so.init) as ex: [print(q, flush=True) for q in ex.map(one, sys.argv[1:])]
