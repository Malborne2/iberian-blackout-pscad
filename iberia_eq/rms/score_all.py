r"""Composite fit score of real-time twin replays against the report: voltages, event timing, losses (S31 sec 82).

usage: python iberia_eq\rms\score_all.py <tag> ... [--sort] [--top N]
Components (report in brackets, sources as volt_match.py / rt_summary.py / slip_summary.py):
  V  [kV]  RMS of: Carmona (Fig 1-10 level) window RMS r 0-30 / 30-57 / 57-76 / 76-79.6 vs WAN; text maxima 442.5 (77) /
           451.4 (78); Badajoz bay 434.0 / busbars 430.2 (r 70); Caceres 431.72 (r 76.42); Granada 417.9 + 3.0 (r 57.2,
           Caparacena 3 kV below the GRA zone mean at r 0).
  T  [s]   mean |dt| (a relay that never trips: 0.3 + 0.15 x its voltage margin [kV], max 2) of: Granada 57.22, named trips (Table 3-1 RTIMES), 90 deg 79.62, f < 49.5 / 49.0 / 48.0 80.18 / 80.60 /
           82.04, tie open 81.40, nuclear G2 / G1 / G3 82.70 / 83.515 / 83.59 (missing event: 2.0 s).
  L  [GW]  RMS of loss since 76 s at 77 / 78 / 79 / 79.62 / 80.5 / 81.5 vs Fig 3-7a/b (729 / 1658 / 2851 / 3834 / 6110 / 7985).
  SCORE_RMAX (env, sec 84): drop timing events and loss points after this report time (80.2: fit scope before separation)
  SCORE = V + w T + L      (w = env SCORE_WT, default 2: 1 s of timing error weighs like w kV; 1 GW of loss error like 1 kV)
"""
import csv, os, re, sys
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(H, "..", "..", "data")
def rd(n):
    R = list(csv.DictReader(open(os.path.join(D, f"targets_fig{n}.csv"), encoding="utf-8")))
    return {k: np.array([float(x[k]) if x[k] else np.nan for x in R]) for k in R[0] if k != "source"}
A35, B110 = rd("3-5"), rd("1-10")
ov = (B110["t_sim_s"] >= 50) & (B110["t_sim_s"] <= A35["t_sim_s"].max()) & np.isfinite(B110["V_carmona_kV"])
CSH = float(np.mean(B110["V_carmona_kV"][ov] - np.interp(B110["t_sim_s"][ov], A35["t_sim_s"], A35["V_carmona_kV"])))
mb = np.isfinite(B110["V_carmona_kV"]); m35 = A35["t_sim_s"] < 50
tc = np.r_[A35["t_sim_s"][m35], B110["t_sim_s"][mb & (B110["t_sim_s"] >= 50)]]; vc = np.r_[A35["V_carmona_kV"][m35] + CSH, B110["V_carmona_kV"][mb & (B110["t_sim_s"] >= 50)]]
from carmona_ref import ref as _cref; tc, vc = _cref()                       # sec 86: Fig 1-8 + zone offset (env CARMONA_REF=fig110: old)
RT = {"R1_Granada": 57.22, "R2_Badajoz4a": 76.443, "R3_Badajoz4b": 76.82, "R5_Segovia": 77.368, "R4_Badajoz5b1": 77.52, "R6_Sevilla": 77.78,
      "R7_BadajozTS3": 78.36, "R8_Caceres": 78.41, "R9_Cadiz": 78.68, "R10_Malaga": 78.846, "R11_Cuenca": 78.951}
RTHR = {"R2_Badajoz4a": ("BAD-TS", 434.9), "R3_Badajoz4b": ("BAD-TS2", 438.6), "R4_Badajoz5b1": ("BAD-TS", 442.9), "R7_BadajozTS3": ("BAD-TS3", 447.6),
        "R6_Sevilla": ("WAN-TS", 436.5), "R9_Cadiz": ("WAN-TS", 438.9), "R8_Caceres": ("CAC", 443.4), "R5_Segovia": ("CYL", 423.3),
        "R10_Malaga": ("GRA", 445.1), "R11_Cuenca": ("VAL", 441.3), "R1_Granada": ("GRA", 425.1)}   # em3.sh --rly-abs / --rly-bus (Granada ~ pre + 13)
LT = (77, 78, 79, 79.62, 80.5, 81.5); LR = (729, 1658, 2851, 3834, 6110, 7985)
SP = ("GRA", "BAD", "BAD-TS", "WAN", "WAN-TS", "SCE", "MAD", "CAT", "CAC", "SE", "VAL")
out = []
for tg in [x for x in sys.argv[1:] if not x.startswith("--") and not x.isdigit()]:
    try: d = np.load(os.path.join(H, "sweep", f"cal_{tg}.npz"), allow_pickle=True)
    except Exception: print(f"{tg:12s} missing"); continue
    r = d["t"] - 12; b = list(d["buses"]); V = d["V"] * (400 if d["V"].max() < 5 else 1); ok = np.cumprod(np.all(np.abs(V) < 800, axis=1)).astype(bool)
    v = lambda n: V[:, b.index(n)]
    E = []
    for a_, b_ in ((0, 30), (30, 57), (57, 76), (76, 79.6)):
        m = (tc >= a_) & (tc < b_); E.append(np.sqrt(np.mean((np.interp(tc[m], r, v("WAN")) - vc[m]) ** 2)))
    vm = V[:, [b.index(x) for x in SP]].max(1)
    E += [np.interp(77, r, vm) - 442.5, np.interp(78, r, vm) - 451.4, np.interp(70, r, v("BAD-TS")) - 434.0, np.interp(70, r, v("BAD")) - 430.2,
          np.interp(76.42, r, v("CAC")) - 431.72, np.interp(57.2, r, v("GRA")) - 420.9]
    Vs = float(np.sqrt(np.mean(np.square(E))))
    txt = open(os.path.join(H, "sweep", f"cal_{tg}.log"), encoding="utf-8", errors="replace").read()
    tr = {}
    for m in re.finditer(r"r +([0-9.]+) s\): (?:relay|event 3) (R\d+_\w+)", txt): tr.setdefault(m.group(2), float(m.group(1)))
    nuc = {}
    for m in re.finditer(r"r +([0-9.]+) s\): nuclear (G\d)", txt): nuc.setdefault(m.group(2), float(m.group(1)))
    oo = re.search(r"r +([0-9.]+) s\): out-of-step: tie", txt)              # the tie opening, not the arming line (sec 82)
    ul = [str(u) for u in d["units"]]; ib = [i for i, u in enumerate(ul) if not u.startswith(("CE", "Morocco"))]; f = 50 * d["w"][:, ib].mean(1)
    an = np.unwrap(np.deg2rad(d["A"][:, b.index("MAD")] - d["A"][:, b.index("CEW")])) * 180 / np.pi
    fx = lambda th: next((r[k] for k in range(len(r)) if ok[k] and r[k] > 70 and f[k] < th), None)
    k90 = next((r[k] for k in range(len(r)) if r[k] > 70 and abs(an[k]) > 90), None)
    pairs = [(tr.get(n), rr) for n, rr in RT.items()] + [(k90, 79.62), (fx(49.5), 80.18), (fx(49.0), 80.6), (fx(48.0), 82.04),
             (float(oo.group(1)) if oo else None, 81.40), (nuc.get("G2"), 82.70), (nuc.get("G1"), 83.515), (nuc.get("G3"), 83.59)]
    # S31 sec 82: a named relay that never tripped is penalised by its voltage margin (near-miss = small penalty), not a flat 2 s
    def miss(nm):
        if nm not in RTHR: return 2.0
        bus, thr = RTHR[nm]; w_ = (r > 70) & ok
        if not w_.any(): return 2.0
        mg = thr - float(np.max(v(bus)[w_])); return float(min(2.0, 0.3 + 0.15 * max(mg, 0.0)))
    names = list(RT) + [None] * (len(pairs) - len(RT))
    dts = [min(abs(x - y), 2.0) if x is not None else (miss(nm) if nm else 2.0) for (x, y), nm in zip(pairs, names)]
    RMAX = float(os.environ.get("SCORE_RMAX", "999"))           # sec 84: fit scope; events whose report time is after RMAX are dropped
    keep = [y <= RMAX for (_, y) in pairs]; Ts = float(np.mean([d_ for d_, k_ in zip(dts, keep) if k_]))
    kw = float(os.environ.get("SCORE_KEY", "0"))                 # sec 82: weight of the key events (90 deg, f < 49.5 / 49.0 / 48.0) in T
    if kw > 0: Ts = (1 - kw) * Ts + kw * float(np.mean([d_ for d_, k_ in zip(dts[len(RT):len(RT) + 4], keep[len(RT):len(RT) + 4]) if k_]))
    k76 = np.argmin(abs(r - 76)); L = d["Pres"][k76].sum() - d["Pres"].sum(1)
    Ls = float(np.sqrt(np.mean([((np.interp(x, r[ok], L[ok]) if x <= r[ok][-1] else L[ok][-1]) - y) ** 2 for x, y in zip(LT, LR) if x <= float(os.environ.get("SCORE_RMAX", "999"))]))) / 1000
    S = Vs + float(os.environ.get("SCORE_WT", "2")) * Ts + Ls                  # env SCORE_WT: kV per s of timing error (sec 82: 3 for c2)
    out.append((S, f"{tg:12s} SCORE {S:5.2f} | V {Vs:4.2f} kV  T {Ts:4.2f} s  L {Ls:4.2f} GW | 4a {tr.get('R2_Badajoz4a', 0):6.2f} Gr {tr.get('R1_Granada', 0):6.2f} "
                f"90 {k90 or 0:6.2f} f49.5 {fx(49.5) or 0:6.2f} f48 {fx(48.0) or 0:6.2f} oos {float(oo.group(1)) if oo else 0:6.2f} | CAC {E[8]:+4.1f} GRA {E[9]:+4.1f}"))
if "--sort" in sys.argv: out.sort()
top = int(sys.argv[sys.argv.index("--top") + 1]) if "--top" in sys.argv else len(out)
for _, ln in out[:top]: print(ln)
