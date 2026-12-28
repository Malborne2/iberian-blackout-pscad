r"""Event watchdog for running PSCAD chains (RUNLOG S34 sec 12, agent claude-main; owner rule 2026-12-09).

usage: python iberia_eq\pscad\run_guard.py [--every 60] [--tol 1.0] [--dry] [--exempt tag,tag] [--once]
Owner rule: a run whose trajectory-changing events depart from the best run (v26c4t) before r 76 is stopped instead of waited for.
Every --every s, for each LIVE run_v2.py stage of the B1 (r 0-55) or B2 (r 55-76) kind (tag ending b1 / b; cold stages *a and stage
C *c are not judged), the trip flags written so far are read from the run's work folder (only the output files holding them) and
compared with c4t's own chain (B1 v26g0600b1, B2 v26g0608b; c4t has exactly one event before r 76: Granada at r 57.12):
  1. Granada (T_R1_Granada) must trip within r 57.12 +- tol (default 1.0 s); not tripped by r 57.12 + tol = late;
  2. no other trip flag (named relays T_R2..R11, zone aggregates T_A*, pump breakers BRKM*, Morocco tie BRKMA, France ties BRKFR)
     may be set before r 76.
A violation stops the stage's driver process tree (stage_variant.py / make_stagec.py and its run_v2.py / PSCAD / v2.exe) by PID
(taskkill /T), never by name. --dry only reports. Log: iberia_eq/pscad/run_guard.log.
"""
import argparse, glob, os, re, subprocess, sys, time
import xml.etree.ElementTree as ET
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument("--every", type=float, default=60.0); ap.add_argument("--tol", type=float, default=0.5)
ap.add_argument("--dry", action="store_true"); ap.add_argument("--exempt", default=""); ap.add_argument("--once", action="store_true")
ap.add_argument("--test", help="self-test (sec 133): judge finished work folders tag=work[=from.snp][,tag=work] at --test-r, print, stop nothing")
ap.add_argument("--test-r", type=float, default=76.0, help="judge only trips up to this r (simulates a live stage at that time)")
ap.add_argument("--gra", type=float, default=57.27, help="reference Granada trip, report time (best run v38gk3ec = report 57.27; S34 sec 153, was c4t 57.12)")
ap.add_argument("--r2", type=float, default=76.943, help="stage C approach-B step 2 (*k3ec): R2_Badajoz4a must trip by this r (report 76.443 + 0.5; S34 sec 153: v41t / v43 tripped r 80.6)"); A = ap.parse_args()
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"); LOG = os.path.join(HERE, "run_guard.log")
MITF = os.path.join(HERE, "mitigation", "MITIGATION_RUNS.txt")   # S35 sec 11 (claude-mac, owner): mitigation (what-if) records, one tag per line
def mit_tags():
    """Mitigation rule: these runs are what-if studies, so relays are EXPECTED to behave differently from the event. They are judged and
    every departure is logged, but they are never stopped (re-read each cycle; new tags apply at once)."""
    try: return {l.split()[0] for l in open(MITF, encoding="utf-8") if l.strip() and not l.startswith("#")}
    except OSError: return set()
MLOG = set()
EX = set(x for x in A.exempt.split(",") if x); STOPPED = set()  # sec 150: granada_probe stages (*gpb, Granada parked on purpose) are not judged; sec 148: (tag, pid) of stopped stages; a rerun with the same tag is watched again
def log(m):
    line = time.strftime("%H:%M:%S ") + m; print(line, flush=True); open(LOG, "a", encoding="utf-8").write(line + "\n")
def procs():
    """(pid, ppid, cmdline) of every python process (PowerShell CIM)."""
    ps = ("Get-CimInstance Win32_Process -Filter \"name='python.exe'\" | ForEach-Object { \"$($_.ProcessId)`t$($_.ParentProcessId)`t$($_.CommandLine)\" }")
    out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True).stdout
    return [(int(p[0]), int(p[1]), p[2]) for p in (ln.split("\t", 2) for ln in out.splitlines()) if len(p) == 3 and p[0].isdigit()]
def trip_channels(work):
    """{channel: (file, column)} for the trip flags of a work folder (infx order = column order across v2_NN.out)."""
    bf = work if os.path.exists(os.path.join(work, "v2.infx")) else os.path.join(work, "v2.gf81_x86"); root = ET.parse(os.path.join(bf, "v2.infx")).getroot(); names = []
    for a in root.iter("Analog"):
        nm = re.sub(r"^Main\(0\)[:\\]", "", a.get("name")); d = int(a.get("dim", "1"))
        names += [nm] if d == 1 else [f"{nm}[{k + 1}]" for k in range(d)]
    files = sorted(glob.glob(os.path.join(bf, "v2_[0-9][0-9].out"))); out, k = {}, 0
    for f in files:
        with open(f) as fh: fh.readline(); first = fh.readline().split()
        ncol = len(first) - 1
        for c in range(ncol):
            if k < len(names) and (names[k].startswith("T_") or names[k] in ("BRKM1", "BRKM3", "BRKMA", "BRKFR")): out[names[k]] = (f, c + 1)
            k += 1
    return out
def first_trips(work):
    """{flag: first time t [s] it is > 0.5} from the files written so far."""
    ch = trip_channels(work); by = {}
    for nm, (f, c) in ch.items(): by.setdefault(f, []).append((nm, c))
    res, tmax, latched = {}, 0.0, set()
    for f, lst in by.items():
        try: a = np.genfromtxt(f, skip_header=1, usecols=[0] + [c for _, c in lst], invalid_raise=False)
        except Exception: continue
        if a.ndim < 2 or not len(a): continue
        tmax = max(tmax, float(a[-1, 0]))
        for j, (nm, c) in enumerate(lst):
            hit = np.flatnonzero(a[:, j + 1] > 0.5); res[nm] = float(a[hit[0], 0]) if len(hit) else None
            if len(hit) and hit[0] == 0: latched.add(nm)                       # already set at the first sample
    return res, tmax, latched
def earlier_trip(snp, nm, t_first):
    """time t of flag nm in the record folder of the earlier stage (the folder of the --from snapshot), or None if that record does not show the trip."""
    try: tr, _, latched = first_trips(os.path.dirname(os.path.abspath(snp)))
    except Exception: return None
    t = tr.get(nm)
    return t if t is not None and nm not in latched and t <= t_first else None
def from_snp(cl):
    m = re.search(r'--from\s+"?([^"\s]+)', cl)
    return m.group(1) if m else None
def judge(tag, work, snp=None):
    tr, tmax, latched = first_trips(work); r_now = tmax - 12.0; why = []
    if tag.endswith("k3ec"):                                     # sec 153: stage C, relays at their own levels: the cascade must start on time
        t2 = tr.get("T_R2_Badajoz4a")
        if (t2 is None and r_now > A.r2) or (t2 is not None and t2 - 12.0 > A.r2): why.append(f"R2_Badajoz4a " + (f"at r {t2 - 12:.2f}" if t2 else f"not tripped by r {r_now:.2f}") + f" (report 76.443, limit {A.r2})")
        return why, r_now, None
    g = tr.get("T_R1_Granada")
    if snp and "T_R1_Granada" in latched:                        # paper / owner 2026-12-28 (sec 240): split runs; a latched flag is not a new trip
        e = earlier_trip(snp, "T_R1_Granada", g)
        if e is not None: g = e                                  # judged by the same rule and tolerance; no record: judged as before (stop)
    if g is not None and abs(g - 12.0 - A.gra) > A.tol: why.append(f"Granada at r {g - 12:.2f} (best {A.gra}, tol {A.tol})")
    if g is None and r_now > A.gra + A.tol: why.append(f"Granada not tripped by r {r_now:.2f} (best {A.gra})")
    for nm, t in sorted(tr.items()):
        if nm == "T_R1_Granada" or t is None: continue
        if t - 12.0 < 76.0: why.append(f"{nm} at r {t - 12:.2f} before r 76 (best: none)")
    return why, r_now, g
if A.test:
    for tw in A.test.split(","):
        tag, work, *snp = tw.split("="); snp = snp[0] if snp else None
        try: tr, tmax, latched = first_trips(work)
        except Exception as e: print(tag, "not readable", type(e).__name__, e); continue
        tr = {k: (v if v is not None and v - 12 <= A.test_r else None) for k, v in tr.items()}
        first_trips_saved = first_trips; first_trips = lambda w, _t=tr, _m=min(tmax, A.test_r + 12), _l=latched, _w=work, _f=first_trips: (_t, _m, _l) if w == _w else _f(w)
        why, r_now, g = judge(tag, work, snp); first_trips = first_trips_saved
        print(f"{tag}: r {r_now:.1f} " + ("DEVIATES: " + "; ".join(why) if why else "ok") + (f" (Granada r {g - 12:.2f})" if g else ""))
    sys.exit(0)
log(f"run_guard start: tol {A.tol} s, every {A.every:g} s, dry {A.dry}, exempt {sorted(EX)}, mitigation (log only) {sorted(mit_tags())}")
while True:
    P = procs(); runs = [(pid, ppid, re.search(r"run_v2\.py\"?\s+(\S+)", cl).group(1), cl) for pid, ppid, cl in P if re.search(r"run_v2\.py\"?\s+(\S+)", cl)]
    for pid, ppid, tag, cl in runs:
        if tag in mit_tags():
            w = re.search(r"--work\s+(\S+)", cl)
            try: why, r_now, g = judge(tag, w.group(1), from_snp(cl)) if w else (None, None, None)
            except Exception as e: why, r_now = f"not judged ({e})", None
            why = "; ".join(why) if isinstance(why, (list, tuple)) else why
            if why and (tag, why) not in MLOG: MLOG.add((tag, why)); log(f"{tag}: MITIGATION what-if run, not stopped: {why}")
            continue
        if tag in EX or tag.endswith("gpb") or (tag, pid) in STOPPED or not (tag.endswith("b1") or tag.endswith("k3ec") or (tag.endswith("b") and not tag.endswith("ab"))): continue
        w = re.search(r"--work\s+(\S+)", cl)
        if not w: continue
        try: why, r_now, g = judge(tag, w.group(1), from_snp(cl))
        except Exception as e: log(f"{tag}: not readable yet ({type(e).__name__})"); continue
        if not why:
            log(f"{tag}: ok to r {r_now:.1f}" + (f" (Granada r {g - 12:.2f})" if g else "")); continue
        driver = next(((p, cl2) for p, pp, cl2 in P if p == ppid), None)
        tgt = driver[0] if driver and re.search(r"stage_variant\.py|make_stagec\.py|build_rt\.py", driver[1]) else pid
        log(f"{tag}: DEVIATES from the best run: {'; '.join(why)} -> " + ("would stop" if A.dry else f"stopping PID {tgt} tree"))
        if not A.dry:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(tgt)], capture_output=True); STOPPED.add((tag, pid))
    if A.once: break
    time.sleep(A.every)
