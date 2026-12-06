r"""Live event watch of a running PSCAD stage against targeted expectations (S31 sec 81; owner: stop a run early once it is
clear the PSCAD behaviour differs from the twin / report, understand why, fix, restart from the snapshot).

usage: python iberia_eq\pscad\event_watch.py --work C:\PSCAD_work\v14 --tag v14b1 [--twin s2a_f] [--expect SPEC ...]
                                             [--dt 60] [--kill] [--vtol 3] [--ttol 0.75]
Reads the solver's legacy output (<work>\v2.gf81_x86\v2.infx + v2_NN.out) incrementally while it is written; report time
r = t - 12. Each expectation is judged as soon as model time has passed its window:
  trip:NAME:R:TOL     named trip T_NAME (> 0.5) inside r = R +- TOL (FAIL if it trips earlier, or has not tripped by R + TOL)
  notrip:NAME:R       T_NAME must not trip before r = R
  v:BUS:R:KV:TOL      3-cycle PMU voltage of V_BUS, mean over r R-0.5..R, within KV +- TOL
  f:HZ:R:TOL          Iberian machine-mean frequency crosses below HZ inside R +- TOL
  twinv:BUS:TOL       continuous: |PSCAD - twin| voltage of BUS (2 s means) <= TOL kV (needs --twin); --drift: minus the
                      offset over the stage's first 2 s
--twin TAG adds, from rms/sweep/cal_TAG.npz/.log: trip:NAME:R:ttol for every named relay trip of the twin; notrip for the
others before the run's end; twinv for WAN, BAD_TS, CAC, GRA, SCE (vtol); f crossings 49.5 / 49.0 / 48.0 (ttol).
Exit (= the notification): first FAIL (with --kill: partial outputs copied to v2_runs\<tag>_partial, solver stopped), or all
expectations judged / the run ended. A status line every --dt s goes to iberia_eq\pscad\watch_<tag>.log.
"""
import argparse, glob, os, re, shutil, subprocess, sys, time
import xml.etree.ElementTree as ET
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("--work", required=True); ap.add_argument("--tag", required=True); ap.add_argument("--twin")
ap.add_argument("--expect", nargs="*", default=[]); ap.add_argument("--dt", type=float, default=60); ap.add_argument("--kill", action="store_true")
ap.add_argument("--vtol", type=float, default=3.0); ap.add_argument("--ttol", type=float, default=0.75)
ap.add_argument("--win", type=float, default=6.0, help="sec 89: twinv averaging window [s] (6 s spans the 0.2 Hz swing); with --drift the offset is the mean over the stage's first window")
ap.add_argument("--vonly", action="store_true", help="sec 93: with --twin, only the twinv drift checks (no twin trip / f expectations)")
ap.add_argument("--drift", action="store_true", help="sec 86: twinv judges the drift: PSCAD - twin minus its mean over the stage's first 2 s (a stage-A offset of 1-2 kV plus +-1.5 kV oscillation stopped v15e)")
a = ap.parse_args()
BUILD = os.path.join(a.work, "v2.gf81_x86"); LOG = os.path.join(HERE, f"watch_{a.tag}.log")
def log(m, echo=False):
    open(LOG, "a", encoding="utf-8").write(time.strftime("%H:%M:%S ") + m + "\n")
    if echo: print(m, flush=True)
# ---------------- expectations
EXP = list(a.expect); TW = None
if a.twin:
    d = np.load(os.path.join(HERE, "..", "rms", "sweep", f"cal_{a.twin}.npz"), allow_pickle=True)
    TW = (d["t"] - 12, [str(b).replace("-", "_") for b in d["buses"]], d["V"] * (400 if d["V"].max() < 5 else 1))
    txt = open(os.path.join(HERE, "..", "rms", "sweep", f"cal_{a.twin}.log"), encoding="utf-8", errors="replace").read()
    tripped = {}
    for m in re.finditer(r"r +([0-9.]+) s\): (?:relay|event 3) (R\d+_\w+)", txt): tripped.setdefault(m.group(2), float(m.group(1)))
    if a.vonly: tripped = {}                                     # sec 93: voltage drift only (twin of another pre-76 design)
    for n, r_ in tripped.items(): EXP.append(f"trip:{n}:{r_}:{a.ttol}")
    for n in ("R1_Granada", "R2_Badajoz4a", "R3_Badajoz4b", "R4_Badajoz5b1", "R5_Segovia", "R6_Sevilla", "R7_BadajozTS3", "R8_Caceres",
              "R9_Cadiz", "R10_Malaga", "R11_Cuenca"):
        if n not in tripped and not a.vonly: EXP.append(f"notrip:{n}:84.5")
    for b in ("WAN", "BAD_TS", "CAC", "GRA", "SCE"): EXP.append(f"twinv:{b}:{a.vtol}")
    w = d["w"]; ul = [str(u) for u in d["units"]]; ib = [i for i, u in enumerate(ul) if not u.startswith(("CE", "Morocco"))]
    fm = (50 * w[:, ib].mean(1)) if w.max() < 5 else w[:, ib].mean(1)
    for hz in ((49.5, 49.0, 48.0) if not a.vonly else ()):
        k = np.where(fm < hz)[0]
        if len(k): EXP.append(f"f:{hz}:{float(TW[0][k[0]]):.2f}:{a.ttol}")
state = {e: None for e in EXP}                                  # None = pending, "PASS ..." / "FAIL ..."
log(f"watch {a.tag} ({BUILD}); {len(EXP)} expectations: " + "; ".join(EXP), echo=True)
# ---------------- incremental reader
NAMES = []; OFF = {}; DATA = {}
def index():
    NAMES.clear()
    for an in ET.parse(os.path.join(BUILD, "v2.infx")).getroot().iter("Analog"):
        dm = int(an.get("dim", "1")); n = re.sub(r"^Main\(0\)[:\\]", "", an.get("name"))
        NAMES.extend([n] if dm == 1 else [f"{n}[{k + 1}]" for k in range(dm)])
def need():
    want = set()
    for e in EXP:
        p = e.split(":")
        if p[0] in ("trip", "notrip"): want.add(f"T_{p[1]}")
        elif p[0] in ("v", "twinv"): want.update(f"V_{p[1]}[{k}]" for k in (1, 2, 3))
        elif p[0] == "f": want.update(n for n in NAMES if n.endswith(":Wspd") and n.startswith("SyncUnit("))
    return want
def read():
    cols = {}
    for i, n in enumerate(NAMES):
        if n in WANT: cols.setdefault(i // 10 + 1, []).append((i % 10 + 1, n))
    for fno, cl in cols.items():
        fn = os.path.join(BUILD, f"v2_{fno:02d}.out")
        if not os.path.exists(fn): continue
        with open(fn, "rb") as fh:
            fh.seek(OFF.get(fno, 0)); raw = fh.read()
        if not raw: continue
        end = raw.rfind(b"\n")
        if end < 0: continue
        OFF[fno] = OFF.get(fno, 0) + end + 1
        rows = [r.split() for r in raw[:end].decode(errors="replace").split("\n")]
        rows = [r for r in rows if len(r) >= 2 and re.match(r"^-?[0-9.]", r[0])]
        if not rows: continue
        L = max(len(r) for r in rows); rows = [r for r in rows if len(r) == L]
        A = np.array(rows, dtype=float)
        DATA.setdefault(("t", fno), []).append(A[:, 0])
        for c, n in cl: DATA.setdefault((n, fno), []).append(A[:, c])
def series(n):
    for (k, fno), v in DATA.items():
        if k == n: return np.concatenate(DATA[("t", fno)]), np.concatenate(v)
    return None, None
def vbus(b):
    t1, x1 = series(f"V_{b}[1]"); t2, x2 = series(f"V_{b}[2]"); t3, x3 = series(f"V_{b}[3]")
    if t1 is None: return None, None
    n = min(len(x1), len(x2), len(x3)); q = pmu(t1[:n], x1[:n], x2[:n], x3[:n], cycles=3); return q["t"] - 12, q["V"]
def fmean():
    ws = [series(n) for n in WANT if n.endswith(":Wspd")]; ws = [s for s in ws if s[0] is not None]
    if not ws: return None, None
    n = min(len(s[1]) for s in ws); F = np.array([s[1][:n] for s in ws]) / (2 * np.pi)
    ib = np.abs(F[:, -1] - np.median(F[:, -1])) < 1.0; return ws[0][0][:n] - 12, F[ib].mean(0)
# ---------------- judge
def judge(rnow):
    for e in EXP:
        if state[e] is not None and not e.startswith("twinv"): continue
        p = e.split(":")
        if p[0] in ("trip", "notrip"):
            tt, x = series(f"T_{p[1]}")
            if tt is None: continue
            k = np.where(x > 0.5)[0]; rt = float(tt[k[0]] - 12) if len(k) else None
            if p[0] == "trip":
                R, tol = float(p[2]), float(p[3])
                if rt is not None: state[e] = ("PASS" if abs(rt - R) <= tol else "FAIL") + f" {p[1]} tripped at r {rt:.2f} (expected {R:.2f} +- {tol:g})"
                elif rnow > R + tol: state[e] = f"FAIL {p[1]} not tripped by r {R + tol:.2f} (expected {R:.2f})"
            else:
                R = float(p[2])
                if rt is not None and rt < R: state[e] = f"FAIL {p[1]} tripped at r {rt:.2f} (not expected before {R:g})"
                elif rnow >= R: state[e] = f"PASS {p[1]} no trip before {R:g}"
        elif p[0] == "v":
            R, kv, tol = float(p[2]), float(p[3]), float(p[4])
            if rnow < R: continue
            rr, vv = vbus(p[1])
            if rr is None: continue
            m = (rr >= R - 0.5) & (rr <= R); v = float(vv[m].mean()); state[e] = ("PASS" if abs(v - kv) <= tol else "FAIL") + f" V_{p[1]} {v:.1f} kV at r {R:g} (expected {kv:g} +- {tol:g})"
        elif p[0] == "f":
            hz, R, tol = float(p[1]), float(p[2]), float(p[3])
            rr, f = fmean()
            if rr is None: continue
            k = np.where(f < hz)[0]; rc = float(rr[k[0]]) if len(k) else None
            if rc is not None: state[e] = ("PASS" if abs(rc - R) <= tol else "FAIL") + f" f < {hz:g} at r {rc:.2f} (expected {R:.2f} +- {tol:g})"
            elif rnow > R + tol: state[e] = f"FAIL f not below {hz:g} by r {R + tol:.2f} (expected {R:.2f})"
        elif p[0] == "twinv" and TW is not None:
            rr, vv = vbus(p[1]); tol = max(float(p[2]), 4.0) if a.drift else float(p[2])   # sec 89: drift floor 4 kV (v15e / v16b1 false kills at 3)
            if rr is None or len(rr) < 10: continue
            g = np.arange(max(rr[0] + a.win / 2, TW[0][0]), rr[-1] - a.win / 2, a.win)
            if not len(g): continue
            mv = np.array([vv[(rr >= x - a.win / 2) & (rr < x + a.win / 2)].mean() for x in g])
            tv = np.array([np.mean(np.interp(np.linspace(x - a.win / 2, x + a.win / 2, 31), TW[0], TW[2][:, TW[1].index(p[1])])) for x in g])
            err = mv - tv
            if a.drift:                                         # sec 86: remove the offset at the stage start
                off = float(err[0]); err = err - off                      # sec 89: offset = the first window's mean difference
            bad = np.where(np.abs(err) > tol)[0]
            if len(bad) >= 2 and bad[1] == bad[0] + 1:
                state[e] = f"FAIL V_{p[1]} differs from twin {a.twin} by {err[bad[0]]:+.1f} / {err[bad[1]]:+.1f} kV at r {g[bad[0]]:.0f}-{g[bad[1]]:.0f} (tol {tol:g})"
            else: state[e] = f"OK V_{p[1]} within {tol:g} kV of the twin to r {g[-1]:.0f} (max {np.abs(err).max():.1f})"
def done_run():
    return not subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name='v2.exe'\" | ? { $_.ExecutablePath -eq '"
                               + os.path.join(BUILD, "v2.exe").replace("/", "\\") + "' } | % { $_.ProcessId }"], capture_output=True, text=True).stdout.strip()
def kill():
    dst = os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), f"{a.tag}_partial"); os.makedirs(dst, exist_ok=True)
    for f in glob.glob(os.path.join(BUILD, "v2_*.out")) + [os.path.join(BUILD, "v2.infx")]: shutil.copy(f, dst)
    subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name='v2.exe'\" | ? { $_.ExecutablePath -eq '"
                    + os.path.join(BUILD, "v2.exe").replace("/", "\\") + "' } | % { Stop-Process -Id $_.ProcessId -Force }"], capture_output=True)
    log(f"KILLED solver; partial outputs in {dst}", echo=True)
# ---------------- loop
while not os.path.exists(os.path.join(BUILD, "v2.infx")) or not glob.glob(os.path.join(BUILD, "v2_*.out")): time.sleep(20)
time.sleep(30); index(); WANT = need(); started = time.time()
while True:
    try: read()
    except Exception as ex: log(f"read error {ex}"); time.sleep(a.dt); continue
    tt = [np.concatenate(DATA[k])[-1] for k in DATA if k[0] == "t"]; rnow = (min(tt) - 12) if tt else -99
    judge(rnow)
    fails = [s for s in state.values() if s and s.startswith("FAIL")]
    log(f"r {rnow:.2f}: " + " | ".join(f"{s}" for s in state.values() if s) + f" | pending {sum(1 for s in state.values() if s is None)}")
    if fails:
        log(f"{a.tag}: FAIL at r {rnow:.2f}: " + "; ".join(fails), echo=True)
        if a.kill: kill()
        sys.exit(1)
    if all(s is not None for e, s in state.items() if not e.startswith("twinv")) and not any(e.startswith("twinv") for e in EXP):
        log(f"{a.tag}: all expectations judged, PASS", echo=True); sys.exit(0)
    if done_run() and time.time() - started > 120:
        log(f"{a.tag}: run ended at r {rnow:.2f}; " + "; ".join(s for s in state.values() if s), echo=True); sys.exit(0)
    time.sleep(a.dt)
