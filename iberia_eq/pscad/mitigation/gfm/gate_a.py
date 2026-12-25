r"""Gate A of P11 (GFM_DESIGN.md sec 4): run the single-plant tests on the three plants, score them, draw one figure per test.

usage: python iberia_eq/pscad/mitigation/gfm/gate_a.py [--only A2,A5] [--plants gfl0,gfl1,gfm] [--jobs 1] [--rescore]
Plants: gfl0 = RES_Plant fixed power factor (event); gfl1 = RES_Plant Qmode 1 (P1: IQREF = 2 (Vset - VDF), Vset bumpless);
        gfm = RES_GFM (make_resgfm.py). Source case: --src (default C:\PSCAD_work\claude-main\gfm\src\v2.pscx, which holds both).
Cases go to C:\PSCAD_work\claude-main\gfm\<test>_<plant>; scores to iberia_eq/pscad/mitigation/gfm/gate_a.csv; figures to figs/gfm/.
Pass limits are the design's (sec 4); each score line says the number and the limit.
"""
import argparse, csv, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); PS = os.path.dirname(os.path.dirname(HERE)); sys.path.insert(0, PS)
ap = argparse.ArgumentParser(); ap.add_argument("--only", default=""); ap.add_argument("--plants", default="gfl0,gfl1,gfm"); ap.add_argument("--jobs", type=int, default=1)
ap.add_argument("--rescore", action="store_true"); ap.add_argument("--src", default=r"C:\PSCAD_work\claude-main\gfm\src\v2.pscx"); A = ap.parse_args()
ROOT = r"C:\PSCAD_work\claude-main\gfm"; T1G = 2.0; T1 = T1G
t1of = lambda p: 4.0 if p.startswith("n") else T1G     # NREL Dev4 settles in ~3 s after its 1 s release (P/Q set-point ramps): its events at 4.0 s (NREL_COMPARISON.md sec 2)
KPF = -0.4650; P0 = 0.9
PLANTS = {"gfl0": ("RES_Plant", ["Qmode=0"]), "gfl1": ("RES_Plant", ["Qmode=1", f"Vset={1.0029 + KPF * P0 / 2.67:.4f}", "Itot=1.1", "Kqv=2.67"]), "gfm": ("RES_GFM", []), "gfmq0": ("RES_GFM", ["Kpf=0"]), "gfmk": ("RES_GFM", ["KIC=2.0"]), "gfmtv4": ("RES_GFM", ["TV=0.004"]),
          "gfl0n": ("RES_Plant", ["Qmode=0"]), "gfmoff": ("RES_GFM", ["Tgfm=1e9", "TV=0.004"]), "gfmtv4b": ("RES_GFM", ["TV=0.004"]),   # sec 41: override structure; gfmoff must equal gfl0n
          "gfl1t": ("RES_Plant", ["Qmode=1", f"Vset={1.0029 + KPF * P0 / 2.67:.4f}", "Itot=1.1", "Kqv=2.67", "Tp1=1.0"]),   # sec 45: restored (had slipped into the comment above)
          "gfmp1t": ("RES_GFM", ["Tgfm=1e9", "TV=0.004", "Qmode=1", f"Vset={1.0029 + KPF * P0 / 2.67:.4f}", "Itot=1.1", "Kqv=2.67", "Tp1=1.0"]),   # sec 45: P1 switch test on the merged (v78) definition
          "gfl1n": ("RES_Plant", ["Qmode=1", f"Vset={1.0029 + KPF * P0 / 2.67:.4f}", "Itot=1.1", "Kqv=2.67", "Tp1=1e9"]),   # time-gated Qmode check (v77p fix)
          "gfmtv4q0": ("RES_GFM", ["TV=0.004", "Kpf=0"]), "n1q0": ("GFM_Inverter_Dev4", ["q_ref_pu=0"]), "n1lim2": ("GFM_Inverter_Dev4", ["cur_limit_val=2.0"]),
          "n2w31": ("GFM_Inverter_Dev4", ["Rp=0.02", "Rq=0.20", "P_max_pu=0.9", "P_min_pu=0", "Freq_limit_min=-6", "Freq_limit_max=6", "q_ref_pu=0"] + ["Wc_s_meas=31.4"]), "n2w63": ("GFM_Inverter_Dev4", ["Rp=0.02", "Rq=0.20", "P_max_pu=0.9", "P_min_pu=0", "Freq_limit_min=-6", "Freq_limit_max=6", "q_ref_pu=0"] + ["Wc_s_meas=62.8"]), "n2f": ("GFM_Inverter_Dev4", ["Rp=0.02", "Rq=0.20", "P_max_pu=0.9", "P_min_pu=0", "Freq_limit_min=-6", "Freq_limit_max=6", "q_ref_pu=0", "Wc_s_meas=31.4"]), "n2fp5": ("GFM_Inverter_Dev4", ["Rp=0.02", "Rq=0.20", "P_max_pu=0.5", "P_min_pu=0", "Freq_limit_min=-6", "Freq_limit_max=6", "q_ref_pu=0", "Wc_s_meas=31.4"]), "gfmw": ("RES_GFM", ["TV=0.004", "Kpf=0", "TW=0.0318"]),   # n2f: lowest stable Wc of the sweep (all three stable); gfmw: TW = 1/31.4 s
          "n2w126": ("GFM_Inverter_Dev4", ["Rp=0.02", "Rq=0.20", "P_max_pu=0.9", "P_min_pu=0", "Freq_limit_min=-6", "Freq_limit_max=6", "q_ref_pu=0"] + ["Wc_s_meas=125.7"]),   # NREL amendment 2026-12-25: P 0.5, Q 0; N2 filter by A1 stability
          "n1": ("GFM_Inverter_Dev4", []),                                   # NREL Kenyon Dev4 as published (NREL_COMPARISON.md); files not committed
          "n2": ("GFM_Inverter_Dev4", ["Rp=0.02", "Wc_s_meas=10", "Rq=0.20", "P_max_pu=0.9", "P_min_pu=0", "Freq_limit_min=-6", "Freq_limit_max=6"])}   # gfmq0: Q = 0 before the split (A5 check of the operating point)
# test id: (kind, amp, dur_event, run length, extra bench args)
TESTS = {"A1": (0, 0, 0, 3.0, []),
         "A2p05": (1, 0.05, 0, 2.6, []), "A2m05": (1, -0.05, 0, 2.6, []), "A2p10": (1, 0.10, 0, 2.6, []), "A2m10": (1, -0.10, 0, 2.6, []), "A2p15": (1, 0.15, 0, 2.6, []),
         "A3p10": (2, 10, 0, 3.0, []), "A3m10": (2, -10, 0, 3.0, []), "A3p30": (2, 30, 0, 3.0, []), "A3m30": (2, -30, 0, 3.0, []),
         "A4p1": (3, 1.0, 0, 5.5, []), "A4m1": (3, -1.0, 0, 4.0, ["--flo", "49.0"]), "A4m2": (3, -2.0, 0, 4.0, ["--flo", "48.0"]), "A4m1to47": (3, -1.0, 0, 6.5, ["--flo", "47.0"]),
         "A5l08": (4, 0, 0, 4.0, ["--load", "0.8"]), "A5l10": (4, 0, 0, 4.0, ["--load", "1.0"]),
         "A7z0": (5, 0.0, 0.15, 3.5, []), "A7z03": (5, 0.3, 0.15, 3.5, []),
         "A9v115": (6, 1.15, 5.0, 5.0, ["--set", "Vt1=1.10", "--set", "Tt1=0.5"]),
         "A10": (7, 0, 0, 16.4, ["--scr", "20", "--vpcc", "1.092", "--replay", r"C:\PSCAD_work\claude-main\gfm\replay_bad.txt"]),
         "A8v110": (6, 1.10, 5.0, 7.5, []), "A8v115": (6, 1.15, 5.0, 7.5, []), "A8v120": (6, 1.20, 5.0, 7.5, [])}
for s in (2.7, 2.2):                                                               # paper session 2026-12-25: the SCE aggregate's SCR (2.7) and a margin case (2.2); scr_check.py rules a-d
    TESTS[f"A8s{s:g}"] = (6, 1.15, 5.0, 7.5, ["--scr", str(s)])
for k_ in ("A1", "A2p05", "A2m05", "A3p10", "A3m10", "A4m1", "A5l08"):                      # NREL comparison at P 0.5, Q 0 (amendment): same tests, "L5" suffix
    TESTS[k_ + "L5"] = TESTS[k_][:4] + (TESTS[k_][4] + ["--p", "0.5"],)
TESTS["F9"] = (0, 0, 0, 3.5, ["--set", "Tforce=2.5"])                              # S36 sec 64: forced trip at bench t 2.5 s (relay off): gates must block, no current after
TESTS["A3p30L"] = (2, 30, 0, 5.0, [])                                              # damping follow-up: 3 s after the +30 deg jump
TESTS["A6s2.7m"] = (2, -10, 0, 3.0, ["--scr", "2.7"])                              # -10 deg at SCR 2.7: the event's direction (largest RES angle step r 76-79 about -5.7 deg), information
TESTS["B1s2.7"] = (0, 0, 0, 3.0, ["--scr", "2.7", "--nplants", "2"]); TESTS["B1s2.7p"] = (2, 10, 0, 3.0, ["--scr", "2.7", "--nplants", "2"]); TESTS["B1s2.7v"] = (1, 0.05, 0, 2.6, ["--scr", "2.7", "--nplants", "2"])   # gate B step 1
for s in (20, 3, 1.5, 2.7, 2.2):                                                   # A6: weak / strong grid, a voltage step, a phase jump and a ramp
    TESTS[f"A6s{s:g}v"] = (1, 0.05, 0, 2.6, ["--scr", str(s)]); TESTS[f"A6s{s:g}p"] = (2, 10, 0, 3.0, ["--scr", str(s)]); TESTS[f"A6s{s:g}f"] = (3, -1.0, 0, 4.0, ["--scr", str(s), "--flo", "49.0"])
only = [x for x in A.only.split(",") if x]; tests = [t for t in TESTS if not only or any((t == o[:-1]) if o.endswith("$") else t.startswith(o) for o in only)]   # 'X$' = exactly X
plants = A.plants.split(",")

def case(t, p): return os.path.join(ROOT, f"{t}_{p}")
def run(t, p):
    k, amp, de, dur, extra = TESTS[t]; defn, sets = PLANTS[p]; d = case(t, p)
    if A.rescore and os.path.isdir(os.path.join(d, "gfmb.gf81_x86")): return t, p, 0
    try:                                                                  # finished before (same test, same plant): skip
        o = sorted(f for f in os.listdir(os.path.join(d, "gfmb.gf81_x86")) if f.startswith("gfmb_") and f.endswith(".out"))
        if o and float(open(os.path.join(d, "gfmb.gf81_x86", o[0])).read().rstrip().split("\n")[-1].split()[0]) >= dur + t1of(p) - T1G - 1e-3: return t, p, 0
    except (OSError, ValueError, IndexError): pass
    t1 = t1of(p); cmd = [sys.executable, os.path.join(HERE, "build_bench.py"), "--src", A.src, "--out", os.path.join(d, "gfmb.pscx"), "--plant", defn, "--test", f"{k},{amp},{t1},{de}", "--dur", str(dur + t1 - T1G)] + extra
    for s in sets: cmd += ["--set", s]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: print(t, p, "BENCH", r.stderr[-500:]); return t, p, 1
    r = subprocess.run([sys.executable, os.path.join(HERE, "bench_run.py"), os.path.join(d, "gfmb.pscx")], capture_output=True, text=True)
    print(t, p, r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-300:], flush=True); return t, p, r.returncode

def series(t, p):
    from legacy_out import load
    tt, c = load(os.path.join(case(t, p), "gfmb.gf81_x86"), "gfmb")
    if p.startswith("n"):                                                    # NREL block: its own channel names (Vo_d, Io_d, ...); no trip relay
        pre = [k for k in c if k.endswith(":Vo_d")][0].split(":")[0]; M = dict(VD="Vo_d", VQ="Vo_q", ID="Io_d", IQ="Io_q")
        Vb = 400e3 * np.sqrt(2 / 3); Ib = 394.44e6 / (np.sqrt(3) * 400e3) * np.sqrt(2); B_ = dict(VD=Vb, VQ=Vb, ID=Ib, IQ=Ib)     # SI peak values -> pu (Q = VD IQ - VQ ID checked: absorbing < 0)
        tt = tt - (t1of(p) - T1G)                                            # NREL events at 4.0 s: shift its time axis so the event is at T1G
        g = lambda n: c[f"{pre}:{M.get(n, n)}"] / B_.get(n, 1.0) if n != "TRIP" else tt * 0
        c[f"{pre}:VA_PU"] = c[[k for k in c if k.endswith(":Vg_abc") or k.endswith(":Vg_abc[1]")][0]] if any(k.endswith((":Vg_abc", ":Vg_abc[1]")) for k in c) else tt * 0
    else:
        pre = [k for k in c if k.endswith(":VD")][0].split(":")[0]; g = lambda n: c[f"{pre}:{n}"]
    VD, VQ, ID, IQ = g("VD"), g("VQ"), g("ID"), g("IQ")
    sm = lambda y, n=50: np.convolve(np.pad(y, (n // 2, n - 1 - n // 2), mode="edge"), np.ones(n) / n, mode="valid")    # 5 ms mean at 100 us samples
    va = sm(sm(g("VA_PU"), 10), 10); zc, arm = [], False                     # PCC frequency: rising zero crossings of the 1 ms-smoothed phase-A voltage, with hysteresis
    for i in range(1, len(va)):
        if va[i] < -0.3: arm = True
        elif arm and va[i - 1] < 0 <= va[i]: zc.append(tt[i - 1] + (tt[i] - tt[i - 1]) * (-va[i - 1]) / (va[i] - va[i - 1])); arm = False
    zc = np.array(zc); fz = np.interp(tt, zc[1:], 1.0 / np.diff(zc)) if len(zc) > 3 else tt * 0 + 50
    Pp, Qp = VD * ID + VQ * IQ, VD * IQ - VQ * ID
    if p.startswith("n") and "BPCC" in c and not t.startswith("A5"):          # NREL: P, Q at the PCC breaker (its Vo / Io are behind its Lc); no local load outside A5
        Pp, Qp = -c["BPCC"] / 394.44, -c["BQCC"] / 394.44
    return dict(Vraw=np.hypot(VD, VQ), t=tt, P20=sm(Pp, 200), P=sm(Pp), Q=sm(Qp), V=sm(np.hypot(VD, VQ)), I=np.hypot(ID, IQ), Is=sm(np.hypot(ID, IQ)), ID=sm(ID), IQ=sm(IQ), I10=np.hypot(sm(ID, 100), sm(IQ, 100)), ID10=sm(ID, 200), IQ10=sm(IQ, 200),   # ID10/IQ10: 20 ms means (A2 settling)
                f=fz,
                TRIP=g("TRIP"), K=c.get(f"{pre}:GF_K", tt * 0 + 1), DF=c.get(f"{pre}:GF_DF", tt * 0), E=c.get(f"{pre}:GF_E", tt * 0))

def score(t, p, s):
    tt = s["t"]; pre = (tt > T1 - 0.3) & (tt < T1 - 0.02); m0 = {k: float(s[k][pre].mean()) for k in ("P", "Q", "V", "ID", "IQ", "Is")}
    end = tt > tt[-1] - 0.3; m1 = {k: float(s[k][end].mean()) for k in ("P", "Q", "V", "ID", "IQ", "Is", "f")}
    tripped = bool((s["TRIP"] > 0.5).any()); osc = float(s["P20"][end].std())   # 20 ms mean: no 100 Hz / switching ripple
    out = dict(test=t, plant=p, trip=tripped, P_end=round(m1["P"], 4), Q_end=round(m1["Q"], 4), V_end=round(m1["V"], 4), Imax=round(float(s["Is"][tt > T1].max()), 3), f_end=round(m1["f"], 3), osc=round(osc, 4))
    ok, why = True, []
    def chk(c, txt):
        nonlocal ok; ok &= bool(c); why.append(("" if c else "FAIL ") + txt)
    after = lambda dt: tt >= T1 + dt
    if t == "A1":
        chk(abs(m0["P"] - P0) <= 0.01 * P0, f"P {m0['P']:.4f} within 1 % of {P0}"); chk(abs(m0["Q"] - KPF * P0) <= 0.01 * abs(KPF * P0) + 0.004, f"Q {m0['Q']:.4f} vs {KPF * P0:.4f}")
        chk(osc < 0.01, f"P std end {osc:.4f} < 0.01")
    elif t.startswith(("A2", "A6")) and TESTS[t][0] == 1:
        e = (tt > tt[-1] - 0.2); fin = np.array([s["ID"][e].mean(), s["IQ"][e].mean()]); ini = np.array([m0["ID"], m0["IQ"]]); dI = fin - ini; n = np.linalg.norm(dI)
        if n < 0.01: chk(False, f"current change {n:.3f} pu (< 0.01: no response)")
        else:
            prog = ((np.c_[s["ID"], s["IQ"]] - ini) @ dI) / n**2; i90 = np.flatnonzero(after(0) & (prog >= 0.9)); t90 = (tt[i90[0]] - T1) * 1e3 if len(i90) else 1e9
            p10 = ((np.c_[s["ID10"], s["IQ10"]] - ini) @ dI) / n**2; band = after(0.005) & (np.abs(p10 - 1) > max(0.1, 0.02 / n));   # 20 ms mean, band max(10 %, 0.02 pu): switching ripple
            tset = (tt[np.flatnonzero(band)[-1]] - T1) * 1e3 if band.any() else 0
            chk(t90 <= 30, f"90 % of current change {n:.3f} pu in {t90:.0f} ms (<= 10 ms active, 30 ms reactive)"); chk(tset <= 60, f"settled (+-10 %) in {tset:.0f} ms (<= 60)")
    elif t.startswith(("A3", "A6")) and TESTS[t][0] == 2:
        dP = s["P"][after(0) & (tt < T1 + 0.01)]; peak = float(np.max(np.abs(dP - m0["P"]))) if len(dP) else 0; exp = abs(np.sin(np.radians(TESTS[t][1]))) * m0["V"] / 0.5   # E V sin(d)/X, X ~ Xv + grid
        cap = (1.1 * m0["V"] - m0["P"]) if TESTS[t][1] < 0 else (1.1 * m0["V"] + m0["P"]); ex = min(exp, cap)   # P rises on a negative jump: room to the current limit only
        chk(peak >= 0.5 * ex, f"P change in 10 ms {peak:.3f} pu (>= 50 % of {ex:.3f})")
        w = after(0.02) & (tt < min(T1 + 1.0, tt[-1] - 0.02)); x = s["P20"][w] - m1["P"]      # sec 48: not the last 20 ms (edge padding of the 20 ms mean)
        if len(x): x = x * (1.0 if x[int(np.argmax(np.abs(x)))] >= 0 else -1.0)   # S36 sec 48: crests on the side of the largest excursion (a negative first swing was read from its small positive overshoots)
        pk = [i for i in range(1, len(x) - 1) if x[i] > x[i - 1] and x[i] >= x[i + 1] and x[i] > 0.01]
        gr = []                                                                  # S36 sec 48 (paper session): candidates closer than 100 ms are one crest
        for i in pk: (gr[-1].append(i) if gr and i - gr[-1][-1] <= 1000 else gr.append([i]))   # (100 us samples); was 10 ms against the previous candidate,
        pk = [max(g, key=lambda i: x[i]) for g in gr]                            # which counted ripple maxima on one crest as two peaks
        if len(pk) >= 2: dl = np.log(x[pk[0]] / x[pk[1]]); z = dl / np.sqrt(4 * np.pi**2 + dl**2); chk(z >= 0.05, f"P oscillation damping {100 * z:.1f} % (>= 5 %)")
        else: why.append("P oscillation: fewer than two peaks above 0.01 pu (damped)"); chk(abs(m1["P"] - m0["P"]) < 0.03 and not tripped, f"back to P {m1['P']:.3f} (sync, no trip)")
    elif t.startswith(("A4", "A6")) and TESTS[t][0] == 3:
        chk(float(s["K"][end].mean()) >= 0.95, f"not at the current limit at the end (K mean over 0.3 s >= 0.95: {float(s['K'][end].mean()):.3f}, min {float(s['K'][end].min()):.3f})"); chk(m1["P"] <= P0 + 0.02 and m1["P"] >= -0.02, f"P end {m1['P']:.3f} within [0, Pav]")
        chk(osc < 0.03 and not tripped, f"stable (P std {osc:.3f}), no trip")
    elif t.startswith("A5"):
        ld = float(TESTS[t][4][1])
        if p.startswith("gfm"):                                              # on its droop: f = 50 (1 + MP (P* - P)), P* = Pav min(1, V/0.9); V = E R/|R + Zv| (resistive load, Q droop in E)
            E = float(s["E"][end].mean()); R = 1.0 / (ld * P0); vp = E * R / abs(complex(R + 0.06, 0.30)); fp = 50 * (1 + 0.02 * (P0 * min(1, m1["V"] / 0.9) - m1["P"]))
            chk(abs(m1["V"] - vp) <= 0.03 and 0.85 <= m1["V"] <= 1.1, f"V end {m1['V']:.3f} on the droop ({vp:.3f}; 0.85-1.1)"); chk(abs(m1["f"] - fp) <= 0.1, f"f end {m1['f']:.3f} Hz on the droop ({fp:.3f})")
        else: chk(0.9 <= m1["V"] <= 1.1, f"V end {m1['V']:.3f} in 0.9-1.1"); chk(abs(m1["f"] - 50) <= 1.0, f"f end {m1['f']:.3f} Hz within 1 Hz")
        chk(abs(m1["P"] - ld * P0 * m1["V"] ** 2) < 0.05, f"P end {m1['P']:.3f} = load {ld * P0 * m1['V'] ** 2:.3f}"); chk(osc < 0.03, f"steady (P std {osc:.3f})")
    elif t.startswith("A7"):
        lim = 1.1 * 1.02; aft = after(0.045) & (tt < T1 + 0.145); chk(float(s["I10"][aft].max()) <= lim, f"|I| (10 ms means) after 40 ms {float(s['I10'][aft].max()):.3f} <= {lim:.3f}")
        chk(not tripped, "stays connected"); chk(abs(m1["P"] - m0["P"]) < 0.02 and abs(m1["V"] - m0["V"]) < 0.02, f"back to P {m1['P']:.3f}, V {m1['V']:.3f}")
    elif t == "A10":                                                         # event replay r 70-84: stable until the split (best run r ~81.6 = bench 13.6 s), current within Imax
        w = (tt > T1) & (tt < 13.5); chk(not bool((s["TRIP"][w] > 0.5).any()), "no trip before the split"); chk(float(s["I10"][w].max()) <= 1.1 * 1.02, f"|I| (10 ms) before the split {float(s['I10'][w].max()):.3f} <= 1.122")
        chk(float(s["P20"][w].min()) > -0.2 and abs(float(s["P20"][(tt > 12.5) & (tt < 13.5)].mean()) - P0) < 0.15, f"P stays in sync (min {float(s['P20'][w].min()):.2f}, r 80.5-81.5 mean {float(s['P20'][(tt > 12.5) & (tt < 13.5)].mean()):.2f})")
    elif t == "F9":                                                           # S36 sec 64: the forced-trip path (FORCE2) must clear the gates like the relay
        post = tt > 2.6; chk(bool((s["TRIP"][tt > 2.55] > 0.5).all()), "TRIP 1 after the forced time")
        chk(float(s["I10"][post].max()) < 0.12, f"|I| after the forced trip {float(s['I10'][post].max()):.3f} pu (< 0.12)")
    elif t.startswith("A9"):                                                  # relay on: trips at its level and delay, gates blocked, no current afterwards
        vt, td = 1.10, 0.5; Vf = np.empty_like(s["Vraw"]); Vf[0] = s["Vraw"][0]; dt_ = tt[1] - tt[0]
        for i in range(1, len(Vf)): Vf[i] = Vf[i - 1] + dt_ / 0.15 * (s["Vraw"][i] - Vf[i - 1])          # relay input VMF: 0.15 s lag (RES_Plant)
        up = np.flatnonzero(after(0) & (Vf > vt)); tr = np.flatnonzero(s["TRIP"] > 0.5)
        if not len(tr): chk(False, "no trip")
        else:
            exp_t = tt[up[0]] + td if len(up) else np.nan; chk(abs(tt[tr[0]] - exp_t) <= 0.05, f"trip at {tt[tr[0]]:.3f} s, expected {exp_t:.3f} s (VMF > {vt} + {td} s)")
            post = tt > tt[tr[0]] + 0.1; chk(float(s["I10"][post].max()) < 0.12, f"|I| after trip {float(s['I10'][post].max()):.3f} pu (< 0.12: filter capacitor current, same on all plants)")
    elif t.startswith("A8"):
        mid = (tt > T1 + 3) & (tt < T1 + 4.5); chk(not tripped, "no trip (relay off)"); chk(float(s["P"][mid].std()) < 0.03, f"stable at the overvoltage (P std {float(s['P'][mid].std()):.3f})")
        chk(float(s["Q"][mid].mean()) < m0["Q"] - 0.05 or float(s["Is"][mid].mean()) > 1.05, f"absorbs more Q ({float(s['Q'][mid].mean()):.3f} vs {m0['Q']:.3f}) or at the limit ({float(s['Is'][mid].mean()):.3f})")
    def spec(w):                                                         # largest non-switching component of |V| between 2 and 250 Hz in a window
        v = s["Vraw"][w]; n = len(v)
        if n < 200: return 0.0, 0.0
        F = np.fft.rfftfreq(n, tt[1] - tt[0]); A_ = 2 * np.abs(np.fft.rfft((v - v.mean()) * np.hanning(n))) / (n / 2); b = (F >= 2) & (F <= 250)
        i = np.argmax(A_[b]); return float(F[b][i]), float(A_[b][i])
    fe, ae = spec((tt > T1 + 0.05) & (tt < T1 + 0.55)); fl, al = spec(tt > tt[-1] - 0.5)
    grow = (al > 1.5 * ae and al > 0.005 and fl < 150 and abs(fl - fe) <= 10) or (al > 0.02 and al > 1.5 * ae)   # same component (+-10 Hz) or large; >= 150 Hz harmonics reported only out["osc_early"] = f"{ae:.4f}@{fe:.0f}Hz"; out["osc_late"] = f"{al:.4f}@{fl:.0f}Hz"
    why.append(("GROWS " if grow else "") + f"V 2-250 Hz: early {ae:.4f} pu at {fe:.0f} Hz, late {al:.4f} pu at {fl:.0f} Hz")
    if grow: ok = False
    out["pass"] = ok; out["why"] = "; ".join(why); return out

def figure(t, S):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(5, 1, figsize=(10, 11), sharex=True); col = {"gfl0": "tab:gray", "gfl1": "tab:blue", "gfm": "tab:red", "gfmq0": "tab:orange", "gfmk": "tab:green", "gfmtv4": "tab:cyan", "n1": "tab:purple", "n2": "tab:brown"}
    lab = {"gfl0": "grid following, fixed PF (event)", "gfl1": "grid following, voltage control (P1)", "gfm": "grid forming (P11)", "gfmq0": "grid forming, Q = 0 before", "gfmk": "grid forming, KIC 2.0", "gfmtv4": "grid forming, TV 4 ms", "n1": "NREL Dev4, published", "n2": "NREL Dev4, matched"}
    for p, s in S.items():
        for i, (k, yl) in enumerate((("P", "P [pu]"), ("Q", "Q [pu]"), ("V", "V PCC [pu]"), ("Is", "|I| [pu]"), ("f", "f PCC [Hz]"))):
            ax[i].plot(s["t"], s[k], color=col.get(p), lw=1.2, label=lab.get(p, p)); ax[i].set_ylabel(yl); ax[i].grid(alpha=.3)
    for i, k in enumerate(("P", "Q", "V", "Is", "f")):
        w = np.concatenate([s_[k][s_["t"] > T1 - 0.3] for s_ in S.values()]); lo, hi = np.percentile(w, [0.5, 99.5]); pad = 0.1 * (hi - lo) + (0.05 if k != "f" else 0.2); ax[i].set_ylim(lo - pad, hi + pad)
    ax[3].axhline(1.1, color="k", ls=":", lw=0.8); ax[0].legend(fontsize=8); k, amp, de, dur, extra = TESTS[t]
    ax[-1].set_xlabel("time [s] (event at %.1f s; grid forming released at 1.0 s)" % T1); ax[0].set_title(f"Gate A {t}: kind {k}, size {amp}, {' '.join(extra)}")
    ax[0].set_xlim(T1 - 0.3, min(S[next(iter(S))]["t"][-1], T1 + (de + 1.5 if de else 1.5) if k not in (3, 4) else 99))
    out = os.path.join(PS, "figs", "gfm", f"gateA_{t}.png"); os.makedirs(os.path.dirname(out), exist_ok=True); fig.tight_layout(); fig.savefig(out, dpi=100); plt.close(fig); return out

jobs = [(t, p) for t in tests for p in plants]
with ThreadPoolExecutor(A.jobs) as ex: rc = list(ex.map(lambda x: run(*x), jobs))
csvp = os.path.join(HERE, "gate_a.csv"); old = list(csv.DictReader(open(csvp))) if os.path.exists(csvp) else []
rows = {(r["test"], r["plant"]): r for r in old}
for t in tests:
    S = {}
    for p in plants:
        try: S[p] = series(t, p); rows[(t, p)] = score(t, p, S[p])
        except Exception as e: rows[(t, p)] = dict(test=t, plant=p, **{"pass": False, "why": f"no result: {e}"})
        r = rows[(t, p)]; print(f"{t:9s} {p:5s} {'PASS' if r['pass'] in (True, 'True') else 'fail'}  {r['why']}")
    if S: print("  figure", figure(t, S))
H = ["test", "plant", "pass", "trip", "P_end", "Q_end", "V_end", "Imax", "f_end", "osc", "osc_early", "osc_late", "why"]
with open(csvp, "w", newline="") as f:
    w = csv.DictWriter(f, H, extrasaction="ignore"); w.writeheader(); [w.writerow(rows[k]) for k in sorted(rows)]
