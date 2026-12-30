r"""Run the built v2 case in its own visible PSCAD (S30). Copies the outputs to C:\PSCAD_work\v2_runs\<tag>.

usage: python iberia_eq\pscad\run_v2.py <tag> --dur 10 [--snap 8.0] [--from <snp>] [--sample 200] [--step 20] [--work C:\PSCAD_work\v2]
  --snap T : write a snapshot at T s (<tag>.snp, copied to the run folder)
  --from F : start from snapshot file F (copied into the build folder after the build; skill P10)
Completion = the last .out sample reaches the end time and EMTDC ends with status code 0.
Error capture (S30 sec 9; the old check missed "Abnormal termination ... Status code = 2000" because that output also
contains "Simulation has ended"): after the build and on every poll the PSCAD message list is read (status error, and the
warnings skill P6.3 treats as errors), the EMTDC output is parsed for its status code and abort lines, and a run with no
new samples for --stall minutes is stopped. Any of these: messages + output tail to run.log, exit code 2.
"""
import argparse, glob, os, re, shutil, subprocess, sys, time
import mhi.pscad

ap = argparse.ArgumentParser()
ap.add_argument("tag"); ap.add_argument("--dur", type=float, default=10.0); ap.add_argument("--snap", type=float)
ap.add_argument("--from", dest="frm"); ap.add_argument("--step", default="20")
ap.add_argument("--sample", default="1000")   # us; S30 sec 23: at 200 us each PSCAD process used 1.2-1.9 cores
ap.add_argument("--work", default=r"C:\PSCAD_work\v2sld"); ap.add_argument("--stall", type=float, default=10.0)
ap.add_argument("--set", nargs="*", default=[])       # extra project settings key=value (S30 sec 23: compileF_opt_level, threads, ...)
ap.add_argument("--affinity")                          # logical CPUs for the solver, e.g. "0" or "8,10" (0-7 = fast Zen 5 cores)
ap.add_argument("--priority")                          # solver priority class: High / AboveNormal / Normal
ap.add_argument("--gui-affinity")                      # logical CPUs for this run's PSCAD window, e.g. "8-23" (compact cores)
ap.add_argument("--screening")                 # reason: mark the run "screening only" (paper 2026-12-28)
ap.add_argument("--patched-report")            # owner 2026-12-28: the start snapshot is patched; gate it and mark the run "screening only"
ap.add_argument("--health-until", type=float)        # stop if the machines' frequency spread exceeds --hspread before this model time
                                                     # S31 sec 28: default ON (= --dur); --no-health restores the old opt-in behaviour
ap.add_argument("--no-health", action="store_true")
ap.add_argument("--no-balance", action="store_true")  # S31 sec 28: skip the pre-release balance check at 4.85 s (cold runs)
ap.add_argument("--stream", choices=["keep", "on", "off"], default="keep")  # S34 sec 122: send_output_ch (Advanced bit 10)
                                                     # + enable_animation (Options bit 4): the window gets every sample of every channel
ap.add_argument("--hspread", type=float, default=0.5) # Hz (S30 sec 21 lesson 1)
a = ap.parse_args()
if not os.environ.get("PSCAD_NO_GUARD_CHECK"):                    # sec 142 (owner, strict): no PSCAD run without the guards
    import subprocess as _sp
    _up = _sp.run(["powershell", "-NoProfile", "-c", "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | % { $_.CommandLine }"],
                  capture_output=True, text=True).stdout
    _miss = [g for g in ("run_guard.py", "affinity_guard.py") if g not in _up]
    if _miss: print(f"RUN FAILED: guard(s) not running: {', '.join(_miss)} (start them first; PSCAD_NO_GUARD_CHECK=1 only for probes)"); sys.exit(1)
if a.health_until is None and not a.no_health: a.health_until = a.dur   # S31 sec 28: health stop on by default
LOCK = os.path.join(a.work, "run_v2.lock")                           # one run per work folder (S30: duplicate launches
if os.path.exists(LOCK):                                              # wrote into the same build folder)
    try:
        opid = int(open(LOCK).read().split()[0])
        import subprocess as _sp
        alive = str(opid) in _sp.run(["tasklist", "/FI", f"PID eq {opid}", "/NH"], capture_output=True, text=True).stdout
    except Exception: alive = False
    if alive: print(f"REFUSED: {a.work} is in use by run_v2 PID {opid}"); raise SystemExit(6)
open(LOCK, "w").write(f"{os.getpid()} {a.tag}")
import atexit; atexit.register(lambda: os.path.exists(LOCK) and open(LOCK).read().split()[0] == str(os.getpid()) and os.remove(LOCK))
OUTD = os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), a.tag); os.makedirs(OUTD, exist_ok=True)
BUILD = os.path.join(a.work, "v2.gf81_x86")


def copy_outputs():
    """Copy the samples, the channel index and the snapshot to the run folder (end of run, and since S31 sec 28 also
    after a failed run, which before had to be copied by hand)."""
    for f in glob.glob(os.path.join(BUILD, "v2_*.out")) + glob.glob(os.path.join(BUILD, "v2.infx")) + glob.glob(os.path.join(BUILD, "*.snp")):
        dst = os.path.join(OUTD, os.path.basename(f))
        if os.path.exists(dst): os.remove(dst)                            # rerun of the same tag
        (shutil.move if f.endswith(".out") else shutil.copy)(f, OUTD)   # S30: no duplicate .out (disk full 2026-11-26)


log = open(os.path.join(OUTD, "run.log"), "w")
def L(*x): print(*x, flush=True); print(*x, file=log, flush=True)
L("work:", a.work)                                                    # read by run_dashboard.py
L(f"start: {time.time():.0f}")                                         # dashboard: Windows keeps a rewritten run.log's creation time
import subprocess as _sp0                                             # S30 sec 25: a solver left over from a killed run of this folder
_sp0.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name='v2.exe'\" | ? { $_.ExecutablePath -eq '"
          + os.path.join(BUILD, "v2.exe").replace("/", "\\") + "' } | % { Stop-Process -Id $_.ProcessId -Force }"], capture_output=True)   # holds v2_01.out
time.sleep(1)
for _f in glob.glob(os.path.join(BUILD, "v2_*.out")): os.remove(_f)   # no stale samples from the previous run
def _hook(et, ev, tb):                                                # S30: any crash is visible in run.log (dashboard)
    import traceback; L("RUN FAILED: " + "".join(traceback.format_exception_only(et, ev)).strip())
    traceback.print_exception(et, ev, tb)
sys.excepthook = _hook
def _busy_low_memory():                                                # paper 2026-12-30: no build next to 8 solvers below 2 GB free
    import ctypes
    class M(ctypes.Structure): _fields_ = [("len", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(n, ctypes.c_ulonglong) for n in ("tot", "free", "a", "b", "c", "d", "e")]
    m = M(); m.len = ctypes.sizeof(M); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    n = subprocess.run(["tasklist", "/FI", "IMAGENAME eq v2.exe", "/NH"], capture_output=True, text=True).stdout.count("v2.exe")
    return n >= 8 and m.free < 2e9
for _k in range(96):
    if not _busy_low_memory(): break
    L("waiting: 8 solvers and less than 2 GB free memory, no build now"); time.sleep(300)
FREE_MIN_GB = 15.0                                                    # owner rule 2026-11-26: C: reached 0 MB with 6 runs
free_gb = shutil.disk_usage(r"C:\PSCAD_work").free / 1e9
if free_gb < FREE_MIN_GB:
    L(f"RUN FAILED: only {free_gb:.1f} GB free on C: (floor {FREE_MIN_GB:.0f} GB); delete recorded run outputs first"); raise SystemExit(4)
BADW = ("short circuit", "open circuit", "floating", "unresolved", "source contention", "below range", "above range", "too small")
def port_error(msgs):
    """S36 sec 418: the failed start was the GUI-solver socket (WinSock 10013 blocked / 10048 in use), not the licence: the port, or None."""
    m = next((re.search(r"server socket [^:\s]*:(\d+)", x) for x in msgs if re.search(r"server socket|WinSock Error #100(13|48)", x) and re.search(r":(\d+)", x)), None)
    if m: return int(m.group(1))
    return 0 if any(re.search(r"WinSock Error #100(13|48)", x) for x in msgs) else None
def reserved_ports():
    """Windows' excluded TCP port ranges, read afresh (Windows changes them); read only."""
    o = subprocess.run(["netsh", "int", "ipv4", "show", "excludedportrange", "protocol=tcp"], capture_output=True, text=True).stdout
    return [(int(a_), int(b_)) for a_, b_ in re.findall(r"^\s*(\d+)\s+(\d+)", o, re.M)]
def port_base(res):
    """S36 sec 419: PSCAD's EMTDC socket ports are SocketPortBase + k*1000 (default 30000). The first base whose ports all miss Windows' reserved ranges."""
    return next((b_ for b_ in range(30000, 31000, 100) if not any(a_ <= b_ + k_ * 1000 <= c_ for a_, c_ in res for k_ in range(35))), 30000)
def set_port_base(ps_, base):
    try:
        if str(ps_.settings().get("SocketPortBase")) != str(base): ps_.settings(SocketPortBase=str(base)); L("PSCAD SocketPortBase:", ps_.settings().get("SocketPortBase"))
    except Exception as x_: L("  (SocketPortBase not set:", repr(x_), ")")
def check_msgs(prj):
    """-> (error texts, {warning text: count}) from PSCAD's message list; warnings in BADW count as errors (skill P6.3)."""
    errs, warns = [], {}
    for m in prj.messages():
        st = str(getattr(m, "status", "")).lower(); tx = f"{getattr(m, 'component', '') or ''} {getattr(m, 'text', m)}".strip()
        if st == "error": errs.append(tx)
        elif st == "warning":
            warns[tx] = warns.get(tx, 0) + 1
            if any(b in tx.lower() for b in BADW) and tx not in errs: errs.append(tx)
    return errs, warns
# Snapshot restarts must keep the clock (S25 trap, RUNLOG S30 sec 14): bit 32 of the project's `Advanced` flags is
# remove_time_offset. Set (default) = the clock restarts at 0 and the start-up switches (S2M 2 s, L2N 5 s) fire again on
# top of the restored state. --from clears it; cold runs set it. Edited in the .pscx before loading (P12);
# pscad_set_project_parameters rejects the flag.
PSCX = os.path.join(a.work, "v2.pscx"); txt_ = open(PSCX, encoding="utf-8").read()
m_ = re.search(r'(<param name="Advanced" value=")(\d+)(")', txt_)
if m_:
    adv = int(m_.group(2)); new_ = (adv & ~32) if a.frm else (adv | 32)
    if new_ != adv:
        open(PSCX, "w", encoding="utf-8").write(txt_[:m_.start(2)] + str(new_) + txt_[m_.end(2):])
    L(f"Advanced {adv} -> {new_} (remove_time_offset {'off: time continues from the snapshot' if a.frm else 'on'})")
if a.stream != "keep":                                    # S34 sec 122: host CPU test (outputs come from the .out files)
    txt_ = open(PSCX, encoding="utf-8").read()
    for key, bit in (("Advanced", 1024), ("Options", 16)):
        m_ = re.search(r'(<param name="%s" value=")(\d+)(")' % key, txt_)
        if m_:
            v = int(m_.group(2)); nv = (v | bit) if a.stream == "on" else (v & ~bit)
            txt_ = txt_[:m_.start(2)] + str(nv) + txt_[m_.end(2):]; L(f"{key} {v} -> {nv} (stream {a.stream})")
    open(PSCX, "w", encoding="utf-8").write(txt_)
os.environ["PATH"] = BUILD + os.pathsep + os.environ.get("PATH", "")      # S30 run-environment fix
import subprocess
def _pscad_pids():
    """Pscad.exe processes started by THIS script (children of this python): a failed launch must not close the
    PSCAD of another run that happened to start at the same time (rp_cascade was killed that way, S30 sec 19)."""
    ps = ("Get-CimInstance Win32_Process -Filter \"Name='Pscad.exe'\" | Where-Object { $_.ParentProcessId -eq "
          + str(os.getpid()) + " } | ForEach-Object { $_.ProcessId }")
    out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True).stdout
    return {int(x) for x in out.split() if x.strip().isdigit()}
# Stage watchdog (S30 sec 23, owner: a run that does not start must not wait for the 10-min stall check): every stage
# has a deadline; past it the run is logged as failed, this script's PSCAD and solver are killed and the script exits.
import threading as _thw
_STAGE = ["launch", time.time(), 300.0]                               # name, start, limit [s]
def stage(name, limit=None):
    _STAGE[:] = [name, time.time(), limit]
    if name: L(f"stage: {name} (limit {limit:.0f} s)" if limit else f"stage: {name}")
def _kill_own():
    ps = ("$p=Get-CimInstance Win32_Process; $k=$p|?{$_.ParentProcessId -eq " + str(os.getpid()) + "}; foreach($q in $k){ "
          "$p|?{$_.ParentProcessId -eq $q.ProcessId}|%{Stop-Process -Id $_.ProcessId -Force -EA 0}; Stop-Process -Id $q.ProcessId -Force -EA 0 }; "
          "$e='" + os.path.join(BUILD, "v2.exe").replace("/", "\\") + "'; $p|?{$_.Name -eq 'v2.exe' -and $_.ExecutablePath -eq $e}|%{Stop-Process -Id $_.ProcessId -Force -EA 0}")
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True)
def _watchdog():
    while True:
        time.sleep(5)
        nm, ts, lim = _STAGE
        if nm and lim and time.time() - ts > lim:
            L(f"RUN FAILED: stage '{nm}' took more than {lim:.0f} s (hung launch / dialog / solver not starting)")
            _kill_own()
            if os.path.exists(LOCK): os.remove(LOCK)
            os._exit(6)
_thw.Thread(target=_watchdog, daemon=True).start()
stage("launch", 300)
# S36 sec 48 / 51: the Educational licence runs at most 8 solvers; a 9th is refused after a clean compile. A machine-wide slot file is taken
# under a lock (solver_slots.py: live solvers + runs that hold a slot and are still building), so two runs that build together cannot both see
# the same free slot. Waits at most 60 min; the slot is released when this script exits.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from solver_slots import acquire as _acq
stage(None)                                                       # the wait for a slot is not part of the 300 s launch limit (P10 failed so, 22:33)
# S36 sec 96 (owner): build ahead. With all slots busy, one run may take the build-ahead token, build now and wait for a slot just
# before its solver starts (on by default since S36 sec 103, after the real-slot test passed; PSCAD_BUILD_AHEAD=0 turns it off).
from solver_slots import acquire_or_prebuild as _acqp, drop_pre as _dropp
_MODE = _acqp(BUILD, log=L) if os.environ.get("PSCAD_BUILD_AHEAD", "1") == "1" else ("slot" if _acq(BUILD, timeout=4 * 3600, log=L) else None)
if not _MODE: L("RUN FAILED: no free solver slot within 4 h"); raise SystemExit(8)   # sec 72: chains may wait for a campaign run to end
stage("launch", 300)
for k_ in range(4):                                                  # S30: launch races when several start together
    before_ = _pscad_pids()
    try: pscad = mhi.pscad.launch(minimize=False, splash=False, timeout=60); break
    except (ConnectionRefusedError, OSError) as e_:
        orphans = _pscad_pids() - before_                            # the failed attempt's window would stay open
        for pid_ in orphans: subprocess.run(["taskkill", "/PID", str(pid_), "/F"], capture_output=True)
        L(f"launch attempt {k_ + 1} failed: {e_!r}; closed orphan PSCAD {sorted(orphans)}"); time.sleep(30 + 30 * k_)
else:
    L("RUN FAILED: PSCAD launch failed 4 times"); raise SystemExit(3)
from pscad_licence import ensure_licence                             # S30 sec 26: the certificate lapses ~every 24 h
if not ensure_licence(pscad, L):
    L("RUN FAILED: no PSCAD licence certificate (see the licence lines above)"); _kill_own(); raise SystemExit(7)
try:
    # S30 sec 25: PSCAD's ip_address setting was the Tailscale address, so EMTDC connected back over Tailscale: with the
    # Cisco AnyConnect VPN up (or Tailscale down) the solver never started. Loopback works in every network state.
    if pscad.settings().get("ip_address") != "127.0.0.1": pscad.settings(ip_address="127.0.0.1")
    L("PSCAD ip_address:", pscad.settings().get("ip_address"))
    set_port_base(pscad, port_base(reserved_ports()))           # put back to 30000 once the solver writes
    if not pscad.licensed():
        c = pscad.get_available_certificates(); c = next(iter(c.values())) if isinstance(c, dict) else c[0]; pscad.get_certificate(c)
    stage("load", 300); pscad.load(os.path.join(a.work, "v2.pscx")); prj = pscad.project("v2")
    # With the clock kept on a restart, time_duration is the length ADDED (sld_snapchk ran on past 32 s, S30 sec 14):
    # --dur stays the END time; the snapshot time is read from the run.log next to the .snp ('SnapTime').
    tsnap = 0.0
    if a.screening:
        L("SCREENING ONLY:", a.screening)
        for d_ in (OUTD, a.work): open(os.path.join(d_, "SCREENING_ONLY"), "w").write(a.screening + "\n")
    if a.frm:
        import snap_gate                                     # patched snapshots (owner 2026-12-28): a report next to the file counts as declared
        rep_ = a.patched_report or (a.frm + ".report.json" if os.path.exists(a.frm + ".report.json") else None)
        if rep_ or snap_gate.screening(os.path.dirname(a.frm)):
            if rep_:
                try: snap_gate.patched(rep_, a.frm, a.work)
                except SystemExit as x_: L("RUN FAILED:", x_.code); raise SystemExit(5)
            L("SCREENING ONLY: started from a patched snapshot" + (f" (report {rep_})" if rep_ else " (continues a screening run)"))
            for d_ in (OUTD, a.work): open(os.path.join(d_, snap_gate.MARK), "w").write(f"patched snapshot: {a.frm}\n")
        elif not a.screening and snap_gate.screening(OUTD): os.remove(os.path.join(OUTD, snap_gate.MARK))
        rl = os.path.join(os.path.dirname(a.frm), "run.log")
        txt_ = open(rl).read() if os.path.exists(rl) else ""
        ms = re.search(r"SnapAbs ([\d.]+)", txt_) or re.search(r"'SnapTime': '?([\d.]+)", txt_)   # S31 sec 69: absolute time first
        if not ms: L("RUN FAILED: snapshot time unknown (no run.log with SnapTime next to the .snp)"); raise SystemExit(5)
        tsnap = float(ms.group(1)); L(f"snapshot time {tsnap} s: run {tsnap} -> {a.dur} s")
    prm = dict(time_duration=f"{a.dur - tsnap:g}", time_step=a.step, sample_step=a.sample, PlotType="1")
    if a.frm:
        prm.update(StartType="1", startup_filename=os.path.basename(a.frm))
    else:
        prm.update(StartType="0")
    if a.snap:
        # S31 sec 69: PSCAD counts SnapTime from the start of THIS run (a restart from v8s1.snp at 23.0 s with SnapTime
        # 27.2 and duration 4.25 s wrote no snapshot): pass the time relative to the start, log the absolute time
        prm.update(SnapType="1", SnapTime=f"{a.snap - tsnap:g}", snapshot_filename=f"{a.tag}.snp"); L(f"SnapAbs {a.snap:g}")
    else:
        prm.update(SnapType="0")
    for kv in a.set: k_, v_ = kv.split("=", 1); prm[k_] = v_
    prj.parameters(**prm); L("run parameters:", {k: prj.parameters().get(k) for k in prm})
    stage("build", 900); prj.build(); stage(None)
    errs, warns = check_msgs(prj)
    for w, k in warns.items(): L(f"build warning x{k}: {w}")
    if errs: L("BUILD ERRORS:"); [L("  ", e) for e in errs[:20]]; raise SystemExit(1)
    if a.frm: shutil.copy(a.frm, os.path.join(BUILD, os.path.basename(a.frm)))
    if _MODE == "pre":                                              # S36 sec 96: built ahead; the solver starts only with a slot
        stage(None); tw_ = time.time(); L("built ahead: waiting for a solver slot")
        if not _acq(BUILD, timeout=4 * 3600, log=L): L("RUN FAILED: built ahead, no free solver slot within 4 h"); _kill_own(); raise SystemExit(8)
        _dropp(); L(f"solver slot taken after {(time.time() - tw_) / 60:.1f} min built ahead")
        if not ensure_licence(pscad, L): L("RUN FAILED: no PSCAD licence certificate after the wait"); _kill_own(); raise SystemExit(7)
    # S30 sec 23: prj.run() BLOCKS until the run ends (and rebuilds first); prj.start() after prj.build() does not start
    # the solver at all. Before this fix the progress / stall / health loop and the solver pin acted only after the run.
    # Now prj.run() runs in a thread and the loop below watches the output files only (no PSCAD calls during the run);
    # to stop a bad run it kills this run's solver, which ends prj.run().
    import threading as _th
    _rerr = []
    def _runner():
        try: prj.run()
        except Exception as e_: _rerr.append(repr(e_))
    import solver_slots as _ss_; _PRI_RUN = _ss_._is_pri(BUILD); _seat_tries = 0      # S36 sec 105
    stage("rebuild + solver start", 600); t0 = time.time(); _rt = _th.Thread(target=_runner, daemon=True); _rt.start()
    last = -1; t_prog = time.time(); tl_prev = None; t_first = None; tl_first = None
    _blocked = []; _port_tries = 0                                    # S36 sec 418: PSCADs whose socket port is blocked
    if a.affinity or a.priority or a.gui_affinity:                                      # pin / prioritise this run's solver (S30 sec 23)
        import subprocess as _sp
        exe = os.path.join(BUILD, "v2.exe").replace("/", "\\")
        mask = sum(1 << int(x) for x in a.affinity.split(",")) if a.affinity else None
        ps_ = ("$t=(Get-Date).AddSeconds(900); do { $q=Get-CimInstance Win32_Process -Filter \"Name='v2.exe'\" | ? { $_.ExecutablePath -eq '"
               + exe + "' }; Start-Sleep -Milliseconds 500 } until ($q -or (Get-Date) -gt $t); if($q){ $pp=Get-Process -Id $q.ProcessId; "
               + (f"$pp.ProcessorAffinity=[IntPtr]{mask}; " if mask else "") + (f"$pp.PriorityClass='{a.priority}'; " if a.priority else "")
               + "'pinned ' + $q.ProcessId + ' mask ' + $pp.ProcessorAffinity + ' prio ' + $pp.PriorityClass } else { 'PIN FAILED: no v2.exe in 900 s' }")
        if a.gui_affinity:                                            # S30 sec 23: keep the GUI off the solver's fast core
            cpus = [x for s in a.gui_affinity.split(",") for x in (range(int(s.split("-")[0]), int(s.split("-")[1]) + 1) if "-" in s else [int(s)])]
            ps_ += ("; Get-CimInstance Win32_Process -Filter \"Name='Pscad.exe'\" | ? { $_.ParentProcessId -eq " + str(os.getpid())
                    + " } | % { $g=Get-Process -Id $_.ProcessId; $g.ProcessorAffinity=[IntPtr]" + str(sum(1 << c for c in cpus)) + "; ' gui ' + $g.Id + ' mask ' + $g.ProcessorAffinity }")
        def _pin():                                                   # in a thread: the progress loop must not wait for it
            _r = _sp.run(["powershell", "-NoProfile", "-Command", ps_], capture_output=True, text=True)
            L("solver:", (_r.stdout.strip() or "PIN FAILED: " + _r.stderr.strip()[-300:]), f"after {time.time() - t0:.0f} s")
        import threading as _th; _th.Thread(target=_pin, daemon=True).start()
    import xml.etree.ElementTree as ETx
    WS = []                                                           # (file no, column) of every SyncUnit Wspd channel
    def _ws_index():
        names = []
        for an in ETx.parse(os.path.join(BUILD, "v2.infx")).getroot().iter("Analog"):
            d = int(an.get("dim", "1")); n = an.get("name")
            names += [n] if d == 1 else [f"{n}[{k + 1}]" for k in range(d)]
        return [(i // 10 + 1, i % 10 + 1) for i, n in enumerate(names) if "SyncUnit(" in n and n.endswith(":Wspd")]
    BAL = {}                                                          # S31 sec 28: (file, col) of TMECH / POUT / DPGOV / DVR per SyncUnit
    def _bal_index():
        names = []
        for an in ETx.parse(os.path.join(BUILD, "v2.infx")).getroot().iter("Analog"):
            d = int(an.get("dim", "1")); n = an.get("name")
            names += [n] if d == 1 else [f"{n}[{k + 1}]" for k in range(d)]
        for i, n in enumerate(names):
            if "SyncUnit(" in n and n.split(":")[-1] in ("TMECH", "POUT", "DPGOV", "DVR"):
                BAL.setdefault(n.split(":")[0], {})[n.split(":")[-1]] = (i // 10 + 1, i % 10 + 1)
    def _balance():
        """Pre-release balance (S31 sec 28): before the 5 s rotor release every unit must hold TMECH = POUT (tail mean, 0.01 pu), DPGOV = 0 (0.001),
        DVR = 0. Start-up offsets in state blocks (PSS washout S31 sec 14, governor lag sec 25) show here at once."""
        if not BAL: _bal_index()
        cache, bad = {}, []
        def val(fno, col):
            if fno not in cache:
                with open(os.path.join(BUILD, f"v2_{fno:02d}.out"), "rb") as fh:
                    fh.seek(0, 2); n = fh.tell(); fh.seek(max(0, n - 20000))
                    rows = [r.split() for r in fh.read().decode(errors="replace").strip().split("\n")[1:-1]]
                    cache[fno] = [r for r in rows if len(r) == len(rows[-1])]
            return sum(float(r[col]) for r in cache[fno]) / len(cache[fno])   # mean of the tail rows: POUT carries +-0.06 pu ripple
        for u, ch in sorted(BAL.items()):
            v = {k: val(*c) for k, c in ch.items()}
            # two tiers (owner, S31 sec 28: no false stops): (value, warn limit, stop limit)
            for nm_, x_, w_, s_ in (("TMECH-POUT", v["TMECH"] - v["POUT"] if "TMECH" in v and "POUT" in v else 0.0, 0.01, 0.02),
                                    ("DPGOV", v.get("DPGOV", 0.0), 0.001, 0.01), ("DVR", v.get("DVR", 0.0), 0.01, 0.05)):
                if abs(x_) > w_: bad.append((abs(x_) > s_, f"{u} {nm_} {x_:+.4f}"))
        return bad, len(BAL)
    bal_done = a.no_balance
    def _spread():
        """frequency spread [Hz] of all machines at the latest common sample (S30 sec 21 lesson 1)."""
        if not WS:
            try: WS.extend(_ws_index())
            except Exception: return None
        fs = []
        for fno, col in WS:
            try:
                with open(os.path.join(BUILD, f"v2_{fno:02d}.out"), "rb") as fh:
                    fh.seek(0, 2); n = fh.tell(); fh.seek(max(0, n - 4000))
                    ln = fh.read().decode(errors="replace").strip().split("\n")[-2].split()
                fs.append(float(ln[col]) / (2 * 3.14159265))
            except Exception: return None
        return (max(fs) - min(fs)) if fs else None
    hbad = 0; smax = {}                                               # S31 sec 28: per-second spread maxima (confirmed growth)
    def kill_solver():
        exe_ = os.path.join(BUILD, "v2.exe").replace("/", "\\")
        subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name='v2.exe'\" | ? { $_.ExecutablePath -eq '"
                        + exe_ + "' } | % { Stop-Process -Id $_.ProcessId -Force }"], capture_output=True)
        _rt.join(120)
    def fail(why, txt=None):
        L("RUN FAILED:", why)
        if _rt.is_alive(): kill_solver()
        if txt is None:
            try: txt = prj.output() or ""
            except Exception: txt = ""
        try:
            e_, w_ = check_msgs(prj)
            for e in e_: L("  error:", e)
            for w, k in w_.items(): L(f"  warning x{k}: {w}")
            if _rerr: L("  prj.run() raised:", *_rerr)                         # S35 sec 18: solver never started (8th-solver failure): log everything
            if not glob.glob(os.path.join(BUILD, "v2_*.out")) or os.path.getmtime(sorted(glob.glob(os.path.join(BUILD, "v2_*.out")))[0]) < t0:
                L("  no output file written: the solver did not start; all PSCAD messages:")
                for m in prj.messages(): L(f"   [{getattr(m, 'status', '')}] {getattr(m, 'component', '') or ''} {getattr(m, 'text', m)}"[:400])
        except Exception as x_: L("  (messages unavailable:", repr(x_), ")")
        L("EMTDC OUTPUT (tail):"); L(txt[-3000:])
        try: copy_outputs(); L("outputs of the failed run copied to", OUTD)       # S31 sec 28 (before: by hand)
        except Exception as x_: L("copy of outputs failed:", repr(x_))
        raise SystemExit(2)
    # paper 2026-12-30 (overnight rules): Part II stage C only (v112_run sets the variable) - stop 5 s of model time
    # after the median machine frequency falls below 47.5 Hz (looked at from r 77 = t 89); the record is kept, exit 0.
    _cstop = os.environ.get("PSCAD_COLLAPSE_STOP") == "1"; _tlow = [None]
    def _fmed():
        if not WS:
            try: WS.extend(_ws_index())
            except Exception: return None
        fs = []
        for fno, col in WS:
            try:
                with open(os.path.join(BUILD, f"v2_{fno:02d}.out"), "rb") as fh:
                    fh.seek(0, 2); n = fh.tell(); fh.seek(max(0, n - 4000))
                    fs.append(float(fh.read().decode(errors="replace").strip().split("\n")[-2].split()[col]) / (2 * 3.14159265))
            except Exception: return None
        return sorted(fs)[len(fs) // 2] if fs else None
    while True:
        _rt.join(10)
        outs = sorted(glob.glob(os.path.join(BUILD, "v2_*.out")))
        tl = None
        if outs and os.path.getmtime(outs[0]) > t0:
            try:
                with open(outs[0], "rb") as fh:
                    fh.seek(0, 2); n_ = fh.tell(); fh.seek(max(0, n_ - 3000))
                    tl = float(fh.read().decode(errors="replace").strip().split("\n")[-2].split()[0])
            except Exception: tl = None
        if tl is not None and t_first is None: t_first, tl_first = time.time(), tl; L(f"solver writing after {t_first - t0:.0f} s (t = {tl:.3f} s)"); stage(None); set_port_base(pscad, 30000)
        if tl is not None and tl != tl_prev: t_prog = time.time(); tl_prev = tl
        port_ = None
        if not _rt.is_alive() and t_first is None and _port_tries < 4:
            try: port_ = port_error([str(x) for x in check_msgs(prj)[0]] + _rerr + [prj.output() or ""])
            except Exception as x_: L("  (messages unavailable:", repr(x_), ")")
        if port_ is not None and not (outs and os.path.getmtime(outs[0]) > t0):
            _port_tries += 1; res_ = reserved_ports(); in_ = any(a_ <= port_ <= b_ for a_, b_ in res_)
            L(f"port blocked: {port_ or '?'} ({'in' if in_ else 'not in'} a Windows reserved range {[r_ for r_ in res_ if r_[1] >= 30000]}): new PSCAD process, try {_port_tries} of 4")
            stage("launch", 300); _blocked.append(pscad)          # the old one stays open so that the new one takes another port
            pscad = mhi.pscad.launch(minimize=False, splash=False, timeout=60)
            if not ensure_licence(pscad, L): L("RUN FAILED: no PSCAD licence certificate"); _kill_own(); raise SystemExit(7)
            if pscad.settings().get("ip_address") != "127.0.0.1": pscad.settings(ip_address="127.0.0.1")
            set_port_base(pscad, port_base(res_))
            stage("load", 300); pscad.load(os.path.join(a.work, "v2.pscx")); prj = pscad.project("v2"); prj.parameters(**prm)
            stage("build", 900); prj.build()
            if a.frm: shutil.copy(a.frm, os.path.join(BUILD, os.path.basename(a.frm)))
            stage("rebuild + solver start", 600); _rerr.clear(); _rt = _th.Thread(target=_runner, daemon=True); _rt.start(); t0 = time.time(); t_prog = t0
            if a.affinity or a.priority or a.gui_affinity: _th.Thread(target=_pin, daemon=True).start()
            continue
        if _blocked and t_first is not None:                          # the solver runs on its port: close the blocked windows (frees their seats)
            for p_ in _blocked:
                try: p_.quit()
                except Exception as x_: L("  (old PSCAD did not quit:", repr(x_), ")")
            _blocked.clear()
        if (not _rt.is_alive() and t_first is None and _seat_tries < 5
                and not (outs and os.path.getmtime(outs[0]) > t0)):          # S36 sec 105: priority run refused a seat: keep the slot, retry in place
            _seat_tries += 1; L(f"solver did not start (seat refused?): the run keeps its slot, retry {_seat_tries} of 5 in 60 s"); time.sleep(60)
            ensure_licence(pscad, L); _rerr.clear(); _rt = _th.Thread(target=_runner, daemon=True); _rt.start(); t0 = time.time(); t_prog = t0; continue
        if _cstop and tl is not None and tl > 89.0 and _rt.is_alive():
            f_ = _fmed()
            if f_ is not None and f_ >= 47.5 and _tlow[0] is not None: L(f"median frequency back at {f_:.2f} Hz at t = {tl:.2f} s: collapse timer reset"); _tlow[0] = None
            if f_ is not None and f_ < 47.5 and _tlow[0] is None: _tlow[0] = tl; L(f"collapse: median frequency {f_:.2f} Hz at t = {tl:.2f} s")
            if _tlow[0] is not None and tl >= _tlow[0] + 5.0:
                L(f"stopped {tl - _tlow[0]:.1f} s after the collapse (t = {tl:.2f} s); record kept, run counts as finished")
                kill_solver(); copy_outputs(); L("outputs copied to", OUTD); _kill_own(); raise SystemExit(0)
        if not _rt.is_alive():                                        # prj.run() returned: judge the end
            txt = prj.output() or ""
            sc = re.findall(r"Status code\s*=\s*(-?\d+)", txt)
            bad = [k for k in ("Abnormal termination", "Runtime Error", "stopped unexpectedly", "Simulation stopped", "ERROR:") if k in txt]
            if _rerr or bad or (sc and sc[-1] != "0"): fail(f"EMTDC: {bad} status code {sc[-1] if sc else '?'} {_rerr}", txt)
            e_, _ = check_msgs(prj)
            if e_: fail("PSCAD error messages", txt)
            outs = sorted(glob.glob(os.path.join(BUILD, "v2_*.out")))
            try: tl = float(open(outs[0]).read().rstrip().split("\n")[-1].split()[0])
            except Exception: tl = None
            if tl is None or tl < a.dur - 0.01: fail(f"run ended early at t = {tl}", txt)
            break
        if time.time() - t_prog > 60 * a.stall: fail(f"no new samples for {a.stall} min (last t = {tl_prev})")
        sp = _spread() if tl is not None else None
        if sp is not None and int(time.time() - t0) % 60 < 10: L(f"health: t = {tl:.2f} s, machine frequency spread {sp * 1000:.1f} mHz")
        if not bal_done and tl is not None and tl >= 4.85 and tsnap < 4.8:
            bal_done = True
            try:
                bb, nu_ = _balance()
                gross = [m_ for g_, m_ in bb if g_]; warn = [m_ for g_, m_ in bb if not g_]
                L(f"balance at t = {tl:.2f} s (pre-release, {nu_} units): " + ("OK" if not bb else f"{len(gross)} gross, {len(warn)} small"))
                if warn: L("  WARNING small start-up offsets: " + "; ".join(warn[:12]))
                if gross: fail("pre-release balance, gross start-up offset: " + "; ".join(gross[:12]))
            except SystemExit: raise
            except Exception as x_: L("balance check unavailable:", repr(x_))
        if a.health_until and sp is not None and 8.0 < tl < a.health_until:
            hbad = hbad + 1 if sp > a.hspread else 0
            if hbad >= 2: fail(f"health: machine frequency spread {sp * 1000:.0f} mHz > {a.hspread * 1000:.0f} mHz at t = {tl:.2f} s")
            smax[int(tl)] = max(smax.get(int(tl), 0.0), sp)               # confirmed growth: three rising whole seconds, above half the limit
            ks_ = sorted(k_ for k_ in smax if k_ < int(tl))[-4:]
            if len(ks_) == 4 and all(smax[ks_[i]] < smax[ks_[i + 1]] for i in range(3)) and smax[ks_[-1]] > a.hspread / 2:
                fail("health: oscillation growing for 3 s, spread per second " + ", ".join(f"{smax[k_] * 1000:.0f}" for k_ in ks_) + " mHz")
        if tl is not None and int(tl) != last and int(time.time() - t0) % 60 < 10:
            L(f"[{time.time() - t0:5.0f} s wall] simulated {tl:.2f} s"); last = int(tl)
    if t_first is not None and tl - tl_first > 0:
        L(f"solver speed: {(time.time() - t_first) / (tl - tl_first):.1f} s wall per simulated s (from the first sample, build excluded)")
    L(f"run done: {a.dur - tsnap:g} s simulated ({tsnap:g} -> {a.dur} s) in {time.time() - t0:.0f} s wall ({(time.time() - t0) / (a.dur - tsnap):.1f} s per simulated s)")
finally:
    stage("quit", 120); set_port_base(pscad, 30000); pscad.quit(); stage(None)
copy_outputs()
L("outputs copied to", OUTD)
# S36 sec 104: keep the slot 60 s after PSCAD quits, so the licence seat is free before the next run starts its solver
# (20:34 a run that took a slot freed seconds earlier was refused as if 9th; one minute later the 8th seat worked).
L("holding the solver slot 60 s for the licence seat to free"); time.sleep(int(os.environ.get("PSCAD_SLOT_COOL", "60")))
