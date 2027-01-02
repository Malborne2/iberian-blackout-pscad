r"""Live PSCAD run dashboard (S30): a local web page with one progress bar per run. Reads files only, changes nothing.

usage: python iberia_eq\pscad\run_dashboard.py [--port 8765] [--hours 12] [--done-min 30] [--host 100.106.88.76]
       python iberia_eq\pscad\run_dashboard.py --clear
then open http://localhost:8765 (the page refreshes itself every 5 s).
Shown (owner request): live runs always; a finished run for --done-min minutes; a failed run until a newer run starts in
the same work folder (a restart) or until cleared. --clear (or the page's 'Clear finished' button; × hides one run) hides every run that is not live now (list in
C:\PSCAD_work\v2_runs\_dashboard_hidden.json) and exits; running servers pick it up on their next refresh.

Sources per run tag (C:\PSCAD_work\v2_runs\<tag>\run.log, written by run_v2.py):
  - duration and snapshot time from the "run parameters" line; work folder from the "work:" line (older runs: the
    folder C:\PSCAD_work\<tag> if it exists, else v2sld for sld_* tags, else v2);
  - state: failed (BUILD ERRORS / RUN FAILED), done (run done), stopped (no live run_v2.py process for the tag: killed;
    shown like a finished run), running (the .out file grows), building/starting;
  - simulated time = first column of the last line of <work>\v2.gf81_x86\v2_01.out, its age flags a stall;
  - speed and ETA from the run.log creation time.
Prevention measures panel (owner 2026-12-25): big-picture progress from mitigation/part2/measures_progress.json, a hand-written file
that is updated after a batch of results has been analysed (not from live runs). It replaces the core panel (--cores brings that back).
Case generation in progress (build_v2.py) shows from <work>\build_v2.log written in the last 10 min.
"""
import argparse, glob, json, os, re, shutil, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ap = argparse.ArgumentParser(); ap.add_argument("--port", type=int, default=8765); ap.add_argument("--hours", type=float, default=12)
ap.add_argument("--done-min", type=float, default=30.0); ap.add_argument("--clear", action="store_true")
ap.add_argument("--cores", action="store_true", help="also show the CPU core panel (hidden since 2026-12-25, owner)")
ap.add_argument("--host", default="127.0.0.1")   # e.g. the Tailscale IP to view it from the phone (tailnet only)
a = ap.parse_args([] if __name__ != "__main__" else None)
RUNS, WORK = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), r"C:\PSCAD_work"
def run_roots():
    """S33 (claude-main): every run root, so the per-agent roots (C:\\PSCAD_work\\<agent>\\v2_runs) show too."""
    roots = [r for r in os.environ.get("PSCAD_RUNS", "").split(";") if r] + [os.path.join(WORK, "v2_runs")]
    roots += glob.glob(os.path.join(WORK, "*", "v2_runs"))
    out = []
    for r in roots:
        k = os.path.normcase(os.path.abspath(r))
        if os.path.isdir(k) and k not in out: out.append(k)
    return out

def last_t(out):
    try:
        with open(out, "rb") as f:
            f.seek(0, 2); n = f.tell(); f.seek(max(0, n - 600)); tail = f.read().decode(errors="replace").strip().split("\n")
        return float(tail[-1].split()[0])
    except Exception:
        return None

_HIST = {}                                           # tag -> [(wall time, sim time)] for the recent speed (sec 128)
_LIVE = [0.0, set()]                                 # (time, tags of live run_v2.py processes), refreshed every 20 s
def live_tags():
    """tags of the run_v2.py processes alive now (S30: a run killed from outside left no end line and showed 'stalled?')."""
    if time.time() - _LIVE[0] > 20:
        import subprocess
        ps = ("Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | % { $_.CommandLine }")
        try:
            out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=30).stdout
            _LIVE[1] = {m.group(1) for m in re.finditer(r"run_v2\.py\"?\s+(\S+)", out)}; _LIVE[0] = time.time()
        except Exception:
            return None
    return _LIVE[1]

HIDDEN = os.path.join(RUNS, "_dashboard_hidden.json")
def hidden():
    try: return json.load(open(HIDDEN))
    except Exception: return {}

TOOLS_Q = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))), "repo", "iberia_eq", "pscad")   # run_guard.log lives in the repo clone
_SR = [0.0, {}]
def stop_reason(tag):
    """S36 sec 72 (owner): why a run stopped, from the campaign state, run_guard, early_watch and forced_check logs; '(normal)' where it is."""
    if time.time() - _SR[0] > 60:
        D = {}; P2 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mitigation", "part2")
        try:
            S = json.load(open(os.path.join(P2, "state.json"), encoding="utf-8"))
            for r in S.get("runs", {}).values():
                t_, res = r.get("name", "") + "c", r.get("res") or {}
                if r.get("stopped"): D[t_] = "stopped by the campaign: collapsed (frequency below 47 Hz after r 84.5" + (f", separation r {res['sep']}" if res.get("sep") else "") + ") - normal"
                elif r.get("cut"): D[t_] = "stopped by the campaign: another size or the search setting answers it (single size / retired) - normal"
                elif r.get("state") == "retry": D[t_] = "ended without an end line; the campaign retries it"
        except (OSError, ValueError): pass
        for lf, pat, txt in ((os.path.join(TOOLS_Q, "run_guard.log"), r"(\S+): DEVIATES from the best run: (.*?) ->", "stopped by run_guard (departs from the best run before r 76): "),
                             (os.path.join(P2, "events.log"), r"early_check flagged (\S+) at r [\d.]+ \(stopped\): (.*)", "stopped by the live early check: "),
                             (os.path.join(P2, "events.log"), r"forced-trip check stopped (\S+): (.*)", "stopped by the forced-trip check: ")):
            try:
                for ln in open(lf, encoding="utf-8", errors="ignore").read().splitlines()[-3000:]:
                    m_ = re.search(pat, ln)
                    if m_: k_ = m_.group(1) if m_.group(1).endswith(("c", "b", "b1")) else m_.group(1) + "c"; D[k_] = txt + m_.group(2)[:120]
            except OSError: pass
        for f in glob.glob(os.path.join(WORK, "claude-main", "gfm", "fcheck_*.txt")) + glob.glob(os.path.join(WORK, "gfm", "fcheck_*.txt")):
            try:
                t_ = open(f, encoding="utf-8", errors="ignore").read()
                if "stopped run" in t_: D[os.path.basename(f)[7:-4]] = "stopped by the forced-trip check: " + (re.findall(r"forced_check: (.*)", t_) or [""])[-1]
            except OSError: pass
        _SR[:] = [time.time(), D]
    return _SR[1].get(tag, "stopped: no end line (killed or crashed); reason not recorded")

_CODES = (                                           # owner 2026-12-26: run tag -> measure code and plain words (first match wins)
    (r"P2sBd(\w+?)K", "P2s", "Reactors in the south only, after {d} s"), (r"P2sB", "P2s", "Reactors in the south only"),
    (r"P2Bd(\w+?)K", "P2d", "Reactors in all zones, after {d} s"), (r"P2Bd(\d+)", "P2d", "Reactors in all zones, after {d} s"),
    (r"P5Ar", "P5", "Higher trip thresholds, 4a timer released"), (r"P2A", "P2", "Reactors that follow the voltage, own relays"), (r"P2B", "P2", "Reactors that follow the voltage, 4a forced"),
    (r"P4b", "P4b", "STATCOM"), (r"P5a", "P5a", "Higher threshold, Badajoz 4a only"), (r"P5c", "P5c", "Longer trip delay"),
    (r"P5A", "P5", "Higher trip thresholds, own relays"), (r"P5B", "P5", "Higher trip thresholds, 4a forced"),
    (r"P6a", "P6a", "HVDC reactive power"), (r"P6b", "P6b", "HVDC power reversal"), (r"C1", "C1", "No load shedding"), (r"[ABD]0", "Base", "No measure"))
_CASES = (                                            # paper 2026-12-27: Final Report cases and trials (full tag, checked first): short badge (owner 2026-12-27), longer title
    (r"v68limC2B", "C2", "Load shedding exactly as planned, base B, Final Report Fig 4-93"),
    (r"v102pv", "PV", "Test of small-solar voltage relays (steps), screening only"),
    (r"v78gkS15U", "GFM", "Grid-forming, 15 % of capacity, nothing forced"),
    (r"v78gkS0[78]", "GFM", "Grid-forming, 7 % of capacity, Badajoz zone only"),
    (r"v76p4ekU", "P4b", "Four planned e-STATCOMs, 600 Mvar, nothing forced"),
    (r"v76p4ek", "P4b", "Four planned e-STATCOMs, 600 Mvar, first two trips forced"),
    (r"v78pcS24", "P1", "Voltage control, 24 % of plants, Spanish grid code settings (2 %, 1 s)"),
    (r"v78poS24", "P1", "Voltage control, 24 % of plants, P.O. 7.4 slow response (3.3 %, 20 s)"),
    (r"v78qa", "P1", "Cold stage for the grid code cases"),
    (r"qlagdef", "TEST", "Load test, not a measure run: old snapshot not usable"),
    (r"v68limP2rL", "P2r", "One 150 Mvar reactor, after the Granada trip"),
    (r"v68limP2r_1L", "P2r", "One 150 Mvar reactor at Granada"),
    (r"v68limP2r", "P2r", "One 150 Mvar reactor at Granada, Final Report Fig 4-113"),
    (r"v76p3F", "P3F", "Tighter voltage control of the synchronous units"),
    (r"v71F10", "FR", "France swing: F6 with earlier Badajoz and Caceres trips"),
    (r"v71F9", "FR", "France swing: F6 with later southern zone trips"),
    (r"v84", "FR", "France swing: stronger north-east lines"),
    (r"v85", "FR", "France swing: longest French path, stronger north-east lines"),
    (r"snpT1c", "TOOL", "Snapshot tool: patched file"),
    (r"snpT0c", "TOOL", "Snapshot tool: unpatched control"),
    (r"v112kgCv", "VL", "v112, loss triggered by voltage (r 76-88)"),
    (r"v112kgCt", "CL", "v112, loss by the clock (r 76-88)"),
    (r"v95kgZ3K17", "FR", "v93 best-run test: Z3, core knee 1.17"),
    (r"v95kgZ3p", "FR", "v93 with pre-calibrated relays"),
    (r"v95kgZ3$", "FR", "v93 best-run test: Z3 settings"),
    (r"v95", "FR", "v93, corrected start"),
    (r"v93sp", "TOOL", "Snapshot test: v93 powers in the v80 snapshot"),
    (r"v93c", "FR", "v93, corrected start"),
    (r"v94c", "FR", "v94, corrected start"),
    (r"v94_try2", "FR", "v94, second try (x1.26, failed gate)"),
    (r"v94_try1", "FR", "v94, first try (x1.26)"),
    (r"v94", "FR", "v94, lines +10 %"),
    (r"v93a08", "FR", "All fixes, load response 0.8 (v93a08)"),
    (r"v93", "FR", "v93, first try (stopped at gate)"),
    (r"v86", "FR", "France swing: longer French path, powers corrected"),
    (r"v87", "FR", "France swing: longer French path, stronger north-east lines, powers corrected"),
    (r"v90", "FR", "invalid: wrong generator trims"),
    (r"v92", "FR", "invalid: wrong generator trims"),
    (r"v80L", "FR", "stopped: replaced by v93"),
    (r"v80kgCf22A12", "FR", "Screening: path 22 + exponent 1.2"),
    (r"v80kgCf22A15", "FR", "Screening: path 22 + exponent 1.5"),
    (r"v80kgZ3K17", "FR", "Final voltage fall: Z3, core knee 1.17"),
    (r"v80kgZ3K20", "FR", "Final voltage fall: Z3, core knee 1.20"),
    (r"v80kgZ2K17", "FR", "Final voltage fall: Z2, core knee 1.17"),
    (r"v80kgCfA12", "FR", "Screening: load exponent 1.2"),
    (r"v80kgCf22", "FR", "Screening: path 22"),
    (r"v80kgAA1", "FR", "Second dip: stiffer Catalonia (22 ohm, Z2)"),
    (r"v80kgAA2", "FR", "Second dip: load exponent 1.5 (Z2)"),
    (r"v80kgAA3", "FR", "Second dip: stiffer Catalonia and load exponent 1.5 (Z2)"),
    (r"v80kgZ2L", "FR", "Separation: Z2 to 88 s, full collapse"),
    (r"v80kgAB1", "FR", "Dips: Z3 with load exponent 1.5"),
    (r"v80kgAB2", "FR", "Separation: Z3, normal late losses, to 88 s"),
    (r"v80kgAC1", "FR", "Dips and final fall: Z2, load exponent 1.5, core knee 1.17"),
    (r"v80kgAD1", "FR", "Late losses x1.25 on AC1"),
    (r"v80kgAD2", "FR", "Late losses x1.0 on AC1"),
    (r"v80kgAD3", "FR", "Late losses x0.75 on AC1"),
    (r"v80kgAE1", "FR", "Late losses x1.5, core 1.21"),
    (r"v80kgAE2", "FR", "Late losses x1.0, core 1.21"),
    (r"v80kgU10", "FR", "Separation: path 22 ohm, 3,520 MW, late losses x1.5"),
    (r"v80kgU11", "FR", "Separation: path 22 ohm, 3,600 MW, late losses x1.5"),
    (r"v80kgS10", "FR", "Separation: as S6, Morocco opens later"),
    (r"v80kgCn", "FR", "v80 + load increase"),
    (r"v80kgU3", "FR", "Separation: path 22 ohm, 3,460 MW, two areas at 80.1 s"),
    (r"v80kgU4", "FR", "Separation: path 22 ohm, 3,300 MW, two areas at 80.1 s"),
    (r"v80kgU5", "FR", "Separation: 2,970 MW, late losses x1.5, two areas at 80.1 s"),
    (r"v80kgU6", "FR", "Separation: 3,135 MW, two areas at 80.5 s"),
    (r"v80kgX1", "FR", "Separation: W1, Morocco opens at 49.5 Hz"),
    (r"v80kgX2", "FR", "Separation: W3, Morocco opens at 49.5 Hz"),
    (r"v80kgY1", "FR", "Separation: W5, late losses x1.5"),
    (r"v80kgY2", "FR", "Separation: W5, normal late losses"),
    (r"v80kgY3", "FR", "Separation: W7, normal late losses"),
    (r"v80kgZ1", "FR", "Separation: Y1, Morocco opens at 49.5 Hz"),
    (r"v80kgZ2", "FR", "Separation: W5, Morocco opens at 49.5 Hz"),
    (r"v80kgZ3", "FR", "Separation: 24 ohm, late losses x1.5, Morocco at 49.5 Hz"),
    (r"v80kgAF1", "FR", "Late losses x2.0 until 80.9 s"),
    (r"v80kgAF2", "FR", "Late losses x2.0 until 80.6 s"),
    (r"v80kgAF3", "FR", "Late losses x1.5 until 80.9 s"),
    (r"v80kgAF4", "FR", "Late losses x2.5 until 80.9 s"),
    (r"v80kgAF5", "FR", "24 ohm path, late losses x2.0 until 80.9 s"),
    (r"v80kgAF6", "FR", "Early late-losses x2.0, rest as reported"),
    (r"v80kgAF7", "FR", "Early late-losses x1.5, rest as reported"),
    (r"v80kgAF8", "FR", "24 ohm path, early x2.0, rest as reported"),
    (r"v80kgAG1", "FR", "nuclear trip 47.6 Hz, late losses x1.0"),
    (r"v80kgAG2", "FR", "nuclear trip 47.6 Hz, late losses x1.5"),
    (r"v80kgAG3", "FR", "nuclear trips at report times"),
    (r"v80kgAH1", "FR", "early losses x2.0, later as reported, nuclear 47.6 Hz"),
    (r"v80kgAH2", "FR", "early losses x1.5, later as reported, nuclear 47.6 Hz"),
    (r"v80kgAI1", "FR", "AH1 with load exponent 2"),
    (r"v80kgAI2", "FR", "AF8 with load exponent 2, nuclear 47.6 Hz"),
    (r"v80kgAJ1", "FR", "26 ohm tie, smaller net-load ramp, load exponent 2"),
    (r"v80kgAJ2", "FR", "26 ohm tie, ramp 2,960 MW"),
    (r"v80kgAJ3", "FR", "26 ohm tie, ramp 2,700 MW"),
    (r"v80kgAK1", "FR", "AI1, all losses as reported"),
    (r"v80kgAK2", "FR", "AI2, all losses as reported"),
    (r"v80kgAK3", "FR", "26 ohm tie, all losses as reported"),
    (r"v80kgAL1", "FR", "26 ohm tie, losses as reported, ramp 2,530 MW"),
    (r"v80kgAL2", "FR", "26 ohm tie, losses as reported, ramp 2,300 MW"),
    (r"v80kgAL3", "FR", "24 ohm tie, losses as reported, ramp 2,950 MW"),
    (r"v80kgAM1", "FR", "AK1, Portuguese loss counted once"),
    (r"v80kgAM2", "FR", "AL1, Portuguese loss counted once"),
    (r"v80kgAM3", "FR", "AK2, Portuguese loss counted once"),
    (r"v80kgAM4", "FR", "AI1, Portuguese loss counted once"),
    (r"v80kgAM5", "FR", "AL3, Portuguese loss counted once"),
    (r"v80kgAN1", "FR", "26 ohm, ramp 2,680 MW, Portuguese loss once"),
    (r"v80kgAN2", "FR", "AN1, later southern Portugal relay"),
    (r"v80kgAN3", "FR", "AK3, Portuguese loss once, later southern Portugal relay"),
    (r"v80kgAO1", "FR", "AI2, Portuguese loss counted once"),
    (r"v80kgAO2", "FR", "AM3, early losses x1.5"),
    (r"v80kgAP1", "FR", "AM4, later southern Portugal relay"),
    (r"v80kgAP2", "FR", "AM3, later southern Portugal relay"),
    (r"v97r26(a|b|k|kg|kb1|kgb)?$", "FR", "v97 base chain, 26 ohm tie"),
    (r"v97(a|b|k|kg|kb1|kgb)?$", "FR", "v97 base chain, generators can leave the grid"),
    (r"v80kgAQ1", "FR", "AN2, both southern Portugal delays longer"),
    (r"v80kgAQ2", "FR", "AQ1, early losses x1.5"),
    (r"v80kgAR1", "FR", "AP2, early losses x1.5"),
    (r"v80kgAR2", "FR", "AQ2, ramp 2,580 MW"),
    (r"v80kgAS1", "FR", "AP2, later GRA and WAN relays"),
    (r"v80kgAS2", "FR", "AR2, later GRA and WAN relays"),
    (r"v80kgAT1", "FR", "26 ohm 2,680, later relays"),
    (r"v80kgAT2", "FR", "AT1, ramp 2,580"),
    (r"v80kgAT3", "FR", "AT1, early x1.25"),
    (r"v80kgAT4", "FR", "AQ2, later relays"),
    (r"v80kgAT5", "FR", "AS1, early x1.25"),
    (r"v80kgAT6", "FR", "AS1, early x1.5"),
    (r"v80kgAT7", "FR", "AT6, ramp 3,080"),
    (r"v80kgAT8", "FR", "AT6, knee 1.23"),
    (r"v80kgAT9", "FR", "AT6, knee 1.19"),
    (r"v80kgAT10", "FR", "AT6, BAD CAC 3.15 s"),
    (r"v80kgAU5", "FR", "AT1, relays 0.3 s later"),
    (r"v80kgAU1", "FR", "AS1, ramp 3,080"),
    (r"v80kgAU2", "FR", "AS1, relays 0.3 s later"),
    (r"v97kgC1p", "FR", "v97: AS1 settings"),
    (r"v97kgC2", "FR", "v97: AT6 settings"),
    (r"v97kgD1", "FR", "v97: AT1 settings, 26 ohm"),
    (r"v97kgE1", "FR", "v97: emergent trips, pre-cal"),
    (r"v97kgE1n", "FR", "v97: emergent trips, normal"),
    (r"v97kgF1", "FR", "v97 26 ohm, breakers 0.2 s"),
    (r"v97kgF2", "FR", "v97 26 ohm, breakers 0.5 s"),
    (r"v97kgF3", "FR", "v97 26 ohm, breakers staggered"),
    (r"v97kgF4", "FR", "v97 26 ohm, one breaker (NW)"),
    (r"v97kgF5", "FR", "v97 26 ohm, two breakers (N, PT)"),
    (r"v97kgH1", "FR", "v97: E1n, published delays"),
    (r"v97kgH2", "FR", "v97: H1, early x1.5"),
    (r"v97kgH3", "FR", "v97: H1, ramp 3,380"),
    (r"v97kgH4", "FR", "v97: H2, ramp 3,380"),
    (r"v97kgH5", "FR", "v97: H2, ramp 3,580"),
    (r"v97kgK1", "FR", "v97: load exp 1.0, CAT/ARA 2.0, ramp 3,480"),
    (r"v97kgK2", "FR", "v97: K1, ramp 3,280"),
    (r"v97kgK3", "FR", "v97: K1, early x1.5"),
    (r"v97kgK4", "FR", "v97: exp 1.2, CAT/ARA 2.0, ramp 3,380"),
    (r"v97kgK5", "FR", "v97: K4, emergent trips"),
    (r"v97kgL1", "DIP", "v97 r55: load exp as K4"),
    (r"v97kgL2", "DIP", "v97 r55: load exp 2.0"),
    (r"v97kgL3", "DIP", "v97 r55: L1, Moroccan PSS gain 20"),
    (r"v97kgL4", "DIP", "v97 r55: Moroccan PSS limit 0.015"),
    (r"v97kgM1", "FR", "v97: exp 1.0 CAT/ARA 2.0, early x1.5, ramp 3,680"),
    (r"v97kgM2", "FR", "v97: exp 1.0 CAT/ARA 2.0, ramp 3,880"),
    (r"v97kgM3", "FR", "v97: exp 1.5 CAT/ARA 2.0, ramp 3,580"),
    (r"v97kgM4", "FR", "v97: M3, early x1.5"),
    (r"v97kgM5", "FR", "v97: exp 1.2, early x1.5, ramp 3,480"),
    (r"v97kgM6", "FR", "v97: exp 1.2, ramp 3,680"),
    (r"v98", "FR", "chain: v97 + load exp 1.2, knee 1.21"),
    (r"v99", "FR", "chain: v97 + load exp 2.0, knee 1.21"),
    (r"v97kgN1", "FR", "v97: H3 + Cuenca 1.089"),
    (r"v97kgN2", "FR", "v97: M1 + Cuenca 1.089"),
    (r"v97kgN3", "FR", "v97: H2, ramp 3,280, Cuenca 1.089"),
    (r"v97kgN4", "FR", "v97: exp 1.5, early x1.5, ramp 3,480, Cuenca 1.089"),
    (r"v97kgN5", "FR", "v97: N2, losses after r 81 x1.2"),
    (r"v97kgN6", "FR", "v97: H1, ramp 3,480, Cuenca 1.089"),
    (r"v100", "FR", "chain: v97 + CAT exp 2.0, knee 1.21"),
    (r"v97kgQ1", "FR", "v97: CAT exp 2.0, early x1.5, ramp 3,530"),
    (r"v97kgQ2", "FR", "v97: Q1, losses after r 81 x1.5"),
    (r"v97kgQ3", "FR", "v97: CAT exp 2.0, ramp 3,680"),
    (r"v97kgQ4", "FR", "v97: CAT/ARA exp 2.0, early x1.5, ramp 3,630"),
    (r"v97kgR1", "FR", "v97: exp 2.0 in CAT ARA CYL NW N PT_N, early x1.5, ramp 3,630"),
    (r"v97kgR2", "FR", "v97: R1, ramp 3,830"),
    (r"v97kgS1", "FR", "v97: CAT exp 2.0, ramp 3,930"),
    (r"v97kgS2", "FR", "v97: CAT exp 2.0, ramp 4,230"),
    (r"v97kgS3", "FR", "v97: exp 1.5 CAT/ARA 2.0, ramp 3,480"),
    (r"v97kgS4", "FR", "v97: exp 1.2 CAT 2.0, ramp 3,680"),
    (r"v97kgS5", "FR", "v97: N6, ramp 3,580"),
    (r"v97kgU1", "FR", "v97: exp 2.0 in R areas, ramp 4,330"),
    (r"v97kgU2", "FR", "v97: exp 1.5, R areas 2.0, ramp 3,780"),
    (r"v97kgU3", "FR", "v97: exp 1.5, R areas 2.0, early x1.5, ramp 3,580"),
    (r"v97kgU4", "FR", "v97: exp 1.2, R areas 2.0, ramp 4,080"),
    (r"v97kgX1", "FR", "v97: S5 with Moroccan H 8 s"),
    (r"v97kgX2", "FR", "v97: X1, ramp 3,480"),
    (r"v97kgX3", "FR", "v97: U1 with Moroccan H 8 s, ramp 4,430"),
    (r"v97kgT5r", "FR", "v97: N3 with Moroccan H 8 s (corrected T5)"),
    (r"v97kgY1", "FR", "v97: U3, ramp 3,730"),
    (r"v97kgY2", "FR", "v97: U3 with Moroccan H 8 s, ramp 3,830"),
    (r"v97kgT1(?![0-9r])", "DIP", "v97: Moroccan H 8 s"),
    (r"v97kgT2(?![0-9r])", "DIP", "v97: Moroccan H 16 s"),
    (r"v97kgT3(?![0-9r])", "DIP", "v97: Moroccan H 32 s"),
    (r"v97kgT4(?![0-9r])", "DIP", "v97: Moroccan H 16 s + PSS"),
    (r"v97kgT5(?![0-9r])", "FR", "v97: N3 with H 8 s (wrong 1045 MW setting)"),
    (r"v97kgV1(?![0-9r])", "DIP", "INVALID (set-points not applied): H 16 s + XCc 0.10"),
    (r"v97kgV2(?![0-9r])", "DIP", "INVALID (set-points not applied): H 16 s + XCc 0.10 + PSS"),
    (r"v100P0b1", "TOOL", "Set-point ripple test"),
    (r"v97kgT6", "FR", "v97: T5r, ramp 3,480"),
    (r"v97kgT7", "FR", "v97: T5r, ramp 3,680"),
    (r"v100P0rb1", "TOOL", "Set-point ripple test, corrected"),
    (r"v97kgV1r", "DIP", "v97: H 16 s + XCc 0.10"),
    (r"v97kgV2r", "DIP", "v97: H 16 s + XCc 0.10 + PSS"),
    (r"v100P0rsb1", "TOOL", "Set-point ripple test, with snapshot"),
    (r"v100P0kb1", "TOOL", "Set-point test, 8 s"),
    (r"v101kg", "FR", "v101: exponent 1.5/2.0 from r 0"),
    (r"v102kg", "FR", "v102: v101 + H 16, XCc 0.10"),
    (r"v103kg", "FR", "v103: v102 + PSS"),
    (r"v104kg", "FR", "v104: v97 + H 16, XCc 0.10"),
    (r"v10[1-4]", "TOOL", "Cold chain, settle stages"),
    (r"don_v[345]", "TOOL", "Donor snapshot"),
    (r"v97kgE1[bc]", "FR", "v97: Badajoz 4a on its relay"),
    (r"v97kgV[12]rc", "FR", "v97: dip change + France swing"),
    (r"v97kgY3", "FR", "v97: Y1, early losses x1.25"),
    (r"v97kgY4", "FR", "v97: Y1, exponent 1.7"),
    (r"v97kgY5", "FR", "v97: Y2, ramp 4,000"),
    (r"v97kgY0", "TOOL", "v97: Y1 without forced losses"),
    (r"v102r29", "FR", "v102: ramp 2,930, clocks"),
    (r"v102ge", "FR", "v102: emergent relays"),
    (r"v101ge", "FR", "v101: emergent relays"),
    (r"v105", "FR", "v105: no rooftop PV driver"),
    (r"v106", "FR", "v106: no PV or load driver"),
    (r"v97kgY6", "FR", "v97: Y5 with H 4 s, 22 ohm"),
    (r"v97kgV8", "DIP", "v97: V4 with XCc 0.30"),
    (r"v97kgV6", "DIP", "v97: V8 + PSS, Iberia"),
    (r"v97kgV7", "DIP", "v97: V8 + PSS, Iberia and Europe"),
    (r"don_v8", "DIP", "Donor snapshot"),
    (r"v97kgV5c2", "DIP+FR", "v97: H 8 s + swing, ramp 4,200"),
    (r"v97kgV5c", "DIP+FR", "v97: H 8 s + swing, ramp 4,000"),
    (r"v97kgV4c", "DIP+FR", "v97: XCc 0.15 + swing, ramp 4,200"),
    (r"v97kgV3", "DIP", "v97: V1r with XCc 0.06"),
    (r"v97kgV4", "DIP", "v97: V1r with XCc 0.15"),
    (r"v97kgV5", "DIP", "v97: V1r with H 8 s"),
    (r"v80kgW5", "FR", "Separation: 22 ohm, 3,660 MW 0.1 s later, cable corrected"),
    (r"v80kgW6", "FR", "Separation: U9 with corrected Morocco cable"),
    (r"v80kgW7", "FR", "Separation: 24 ohm, 3,180 MW 0.1 s later, cable corrected"),
    (r"v80kgW1", "FR", "Separation: U3 with corrected Morocco cable"),
    (r"v80kgW2", "FR", "Separation: W1, two areas at 79.95 s"),
    (r"v80kgW3", "FR", "Separation: U2 with corrected Morocco cable"),
    (r"v80kgW4", "FR", "Separation: W2, load exponent 1.5 (upper bound)"),
    (r"v80kgU9", "FR", "Separation: path 22 ohm, 3,520 MW"),
    (r"v80kgU7", "FR", "Separation: as U2, normal late losses"),
    (r"v80kgU8", "FR", "Separation: as U2, late losses x1.5"),
    (r"v80kgU1", "FR", "Separation: 2,970 MW, two areas trip at 80.1 s"),
    (r"v80kgU2", "FR", "Separation: 3,060 MW, two areas trip at 80.1 s"),
    (r"v80kgT1", "FR", "Separation: 3,060 MW, Morocco later"),
    (r"v80kgT2", "FR", "Separation: 2,750 MW earlier, Morocco later"),
    (r"v80kgT3", "FR", "Separation: 3,060 MW + late losses x1.5, Morocco later"),
    (r"v80kgT4", "FR", "Separation: 3,060 MW, Morocco latest"),
    (r"v80kgS6", "FR", "Separation: 3,300 MW + late losses x1.5"),
    (r"v80kgS7", "FR", "Separation: 3,300 MW + late losses x2.0"),
    (r"v80kgS8", "FR", "Separation: 3,450 MW + late losses x1.5"),
    (r"v80kgS9", "FR", "Separation: 3,300 MW earlier + late losses x1.5"),
    (r"v80kgS1", "FR", "Separation: loss 3,060 MW"),
    (r"v80kgS2", "FR", "Separation: loss 3,080 MW, later"),
    (r"v80kgS3", "FR", "Separation: loss 2,800 MW"),
    (r"v80kgS4", "FR", "Separation: loss 3,300 MW"),
    (r"v80kgS5", "FR", "Separation: 3,060 MW + late losses x1.5"),
    (r"v80kgCf", "FR", "Screening: base"),
    (r"v80kgCf", "FR", "v80 + load increase, forced trips"),
    (r"v80kgCz", "FR", "v80, forced trips, no load increase"),
    (r"v88", "FR", "France swing: real border line lengths, powers corrected"),
    (r"v81", "FR", "France swing: longer French path, stronger north-east lines"),
    (r"v82", "FR", "France swing: longer French path"),
    (r"v83", "FR", "France swing: real border line lengths"),
    (r"v71F8", "FR", "France swing: F1 with all generator powers corrected"),
    (r"v80kgCp", "FR", "France swing: pre-calibrated relays"),
    (r"v80kgC", "FR", "France swing: normal relays"),
    (r"v80", "FR", "France swing: full run, overloaded generator corrected"),
    (r"v79(?!h)", "FR", "France swing: full run with corrected generator powers"),
    (r"v71F6", "FR", "France swing: F1 with overloaded generator corrected"),
    (r"v68F7", "FR", "France swing: F5 with overloaded generator corrected"),
    (r"v68gw4S1Y6gon3", "FR", "Filters off after a trip (gates on)"),
    (r"v68F5", "FR", "France swing: best run with earlier plant losses"),
    (r"v71F1", "FR", "France swing: earlier plant losses"),
    (r"v71F2", "FR", "France swing: + real tie lengths"),
    (r"v71F3", "FR", "France swing: + stiffer Spanish lines"),
    (r"v71F4", "FR", "France swing: + both"),
    (r"v71", "CAL", "Trial: stronger path to France (31.9 ohm), not a prevention measure"))
_CHAINS = ((r"v78gk", "GFM", "Grid-forming plants"), (r"v78pk", "P1", "Plants in voltage control"), (r"v79h", "P7", "More inertia"),
           (r"v76p10", "P10", "Lower starting voltage"), (r"v76p3", "P3", "Synchronous units absorb more"), (r"v76p4h", "P4", "Synchronous condensers, half size"), (r"v76p4", "P4", "Synchronous condensers"),
           (r"v76p8", "P8", "Small PV rides through"))
BEST = ("v105kb1", "v105ge2b", "v105ge2Cc")                  # best run (user 2026-12-30): marked and never aged off the page
_P2 = (("p2REF", "REF", "Reference: no measure"), ("p2P5c", "P5c", "Longer trip delay"), ("p2P6a", "P6a", "HVDC absorbs reactive power"), ("p2P6b", "P6b", "HVDC reverses"),
       ("p2C1", "C1", "No load shedding"), ("p2C2", "C2", "Load shedding as planned"), ("p2P2s1", "P2s1", "Reactors in the south after 1 s"), ("p2P2s3", "P2s3", "Reactors in the south after 3 s"),
       ("p2P8", "P8", "Small PV rides through"), ("p2r", "P2r", "One reactor at Granada"), ("p5", "P5", "Higher trip thresholds"), ("p4e", "P4e", "Planned e-STATCOMs"),
       ("p4", "P4", "Synchronous condensers"), ("p7", "P7", "Inertia +20 %"), ("p10s800", "P10", "Lower starting voltage, 800 Mvar"), ("p10", "P10", "Unstable before the event (1,200 Mvar)"), ("p1", "P1", "Plants in voltage control"),
       ("p3f", "P3F", "Synchronous units hold voltage more tightly"), ("gfm34", "GFM34", "Grid-forming outside the south"), ("gfm", "GFM", "Grid-forming plants"), ("p2REF0", "REF", "v112 reference, small-PV band 0 MW"), ("gfm0", "GFM24", "grid-forming 24 % (band 0 MW)"), ("p1_0", "P1", "renewables control voltage (band 0 MW)"), ("gfm34_0", "GFM34", "grid-forming outside the south (band 0 MW)"), ("p3f0", "P3F", "tighter voltage control (band 0 MW)"), ("p2r0", "P2r", "Granada reactor (band 0 MW)"), ("p5_0", "P5", "higher trip thresholds (band 0 MW)"), ("p4_0", "P4", "condensers (band 0 MW)"), ("p7_0", "P7", "inertia +20 % (band 0 MW)"), ("p4e0", "P4e", "e-STATCOMs 600 Mvar (band 0 MW)"), ("p10s800_0", "P10", "lower starting voltage (band 0 MW)"), ("p2P2s1_0", "P2s 1s", "south reactors after 1 s (band 0 MW)"), ("p2P2s3_0", "P2s 3s", "south reactors after 3 s (band 0 MW)"), ("p2P5c0", "P5c", "5 s trip delay (band 0 MW)"), ("p2P6a0", "P6a", "HVDC absorbs Q (band 0 MW)"), ("p2P6b0", "P6b", "HVDC reverses (band 0 MW)"), ("p2C1_0", "C1", "no load shedding (band 0 MW)"), ("p2C2_0", "C2", "shedding as planned (band 0 MW)"), ("rgma", "FULL", "v112, Granada signal measurement"), ("fa2L", "RLY", "Run A, listed losses by relay"), ("fa2", "FULL", "v112 final A"), ("fc", "FULL", "v112 final C, tested settings"), ("fd", "FULL", "v112 final D, Granada lower"), ("fe", "FULL", "v112 final E, Granada higher"), ("ff", "FULL", "v112 final F, 4a earlier"), ("fg", "FULL", "v112 final G, short group delays"), ("fa", "FULL", "v112 final A, 9.90 s (stopped)"), ("fb", "FULL", "v112 final B"), ("rq2", "FULL", "v112 final, no change during the run"), ("r4qy", "FULL", "v112, preview of G, 4a 9.86"), ("r4y", "FULL", "v112 G, short group delays"), ("r4z", "FULL", "v112, Granada backup, collapse"), ("r4q", "FULL", "v112, preview of final A"), ("r4p", "FULL", "v112, preview of final A (stopped)"), ("r4", "FULL", "v112, Granada backup setting"), ("r3y", "FULL", "v112, Granada 1.03147, shortest group delays"), ("r3", "FULL", "v112, Granada 1.03147 from r 55"), ("rq", "FULL", "v112 final, no change during the run"), ("r2y", "FULL", "v112, 4a 1.0731, shortest group delays"), ("r2", "FULL", "v112, 4a 1.0731 from r 55"), ("rk", "FULL", "v112 from the start, all settings fixed"), ("rG4p2y", "C4a", "v112, 4a 1.0746, group trips earlier"), ("rG4", "G4a", "Badajoz 4a relay test"), ("ra", "FULL", "v112 from the start, all settings fixed"), ("kgCm78", "EMG", "v112, small-PV band 7,800 MW (timers)"), ("kgCm62", "EMG", "v112, small-PV band 6,200 MW (timers)"), ("kgCm75", "EMG", "v112, small-PV band 7,500 MW (timers)"), ("kgCm70", "EMG", "v112, small-PV band 7,000 MW (timers)"), ("kgCm9", "EMG", "v112, small-PV band 8,900 MW (timers)"), ("kgCm11", "EMG", "v112, small-PV band 11,100 MW (timers)"), ("kgCm14", "EMG", "v112, small-PV band 14,000 MW (timers)"), ("ge2Cw", "VL", "v112, every trip on its own relay"), ("ge2Cy", "VL", "v112, group trips earlier"), ("ge2Cz", "VL", "v112, half small PV"), ("ge2Cx", "VL", "v112, every trip on its own relay + 300 MW small PV"), ("kgCw", "VL", "v112, voltage trigger, six groups, true loss size"), ("kgCx", "VL", "v112, voltage trigger, six groups + 300 MW small PV"), ("kgCv15", "VL", "v112, voltage trigger, trips 0.15 s later"), ("kgCv30", "VL", "v112, voltage trigger, trips 0.30 s later"), ("kgCv", "VL", "v112, loss triggered by voltage"), ("kgCt", "CL", "v112, loss by the clock"), ("kgC", "EMG", "v112 early look: too late, band being corrected"), ("ge2C", "EMG", "v112, all relays emergent, 4a 1.0703, no unnamed ramp"), ("geC", "EMG", "v112, relays emergent, no unnamed ramp"), ("ge", "EMG", "v112, all relays emergent"), ("d", "BASE", "v112 on the v105 base"), ("", "BASE", "Base case v112, no measure"))
def chain_label(tag):                                    # paper 2026-12-30: chains v101-v110, every stage; short code first, stage in the title
    if tag.startswith("v112A"):                          # paper 2027-01-02: Part II 3.0; v112A<code>[_E|_F[C]] + record suffix
        m = re.match(r"v112A(gfm34|gfm|p10|p1|p2r|p2s1|p2s3|p3f|p4e|p4|p5c|p5|p6a|p6b|p7|c1|c2|ref)(?:_([EF])(C?))?", tag)
        if m:
            c = {"gfm34": "GFM34", "gfm": "GFM", "p10": "P10", "p1": "P1", "p3f": "P3F", "p4e": "P4e", "p4": "P4", "p7": "P7", "ref": "REF", "c1": "C1", "c2": "C2"}.get(m[1], "P" + m[1][1:])
            st = "0-55 s" if not m[2] else ("forced" if m[2] == "F" else "own relays") + (", from 76 s" if m[3] else ", 55-76 s")
            return c, f"{c}, Part II 3.0, {st}"
    if tag.startswith("v112"):                           # paper 2026-12-30: Part II on base v112
        return next((c, t) for p, c, t in _P2 if tag[4:].startswith(p))
    if tag.startswith("v111"): return "BASE", "chain v111"
    if tag.startswith("v102st"): return "ST", "Start-up check"
    if tag.startswith("v102pvB"): return "PV", "Small-PV voltage relays, narrower band"
    if tag.startswith("v105ge2"): return "BR", ("BEST RUN: " if tag in BEST else "") + "v105, all relays emergent"
    if tag.startswith("v105geC"): return "BR", "Best-run candidate: v105, all relays emergent"
    if tag.startswith("v102pv"): return "PV", "Test of small-solar voltage relays (steps), screening only"
    if re.match(r"v\w+p2REF", tag): return "REF", "Part II reference: no measure"
    m = re.match(r"v(10\d|110)(?!\d)(.*)$", tag)
    if not m: return None
    v, rest = int(m[1]), m[2]
    stage = "cascade 76-88 s" if rest.endswith("c") else "0-55 s" if rest.endswith(("a", "b1")) else "55-76 s" if rest.endswith("b") else ""
    less = {105: "less import: driver -228 MW", 106: "less import: driver -545 MW", 107: "frequency: v105 with weaker load response",
            108: "v105 + G6/G7 slow control", 109: "v106 + G6/G7 slow control", 110: "v105 + slow control halved"}
    if v in (101, 102) and rest.startswith("ge"): code, txt = "EMG", f"v{v}, all relays emergent"
    elif v == 102 and rest.startswith("kgQ"): code, txt = "VOLT", "v102, G6/G7 slow control as other units"
    elif v == 102 and rest.startswith("kgF"): code, txt = "VOLT", "v102, slow control off (diagnostic)"
    elif v == 102 and rest.startswith("kgH"): code, txt = "VOLT", "v102, slow control halved"
    elif v in less: code, txt = ("IMP" if v < 107 else "F" if v == 107 else "IMP+V"), less[v] + (", relays emergent" if rest.startswith("ge") else "")
    elif v <= 104 and (re.match(r"[rs]\d", rest) or rest.startswith("kgC")): code, txt = "FR", "France swing: ramp test"
    else: code, txt = "BASE", f"chain v{v}"
    best = "BEST RUN: " if tag in BEST else ""        # user 2026-12-30, relayed by the paper session
    return code, best + txt + (f", {stage}" if stage else "")
def label(tag):
    """(code, plain words) of a run tag; ('', '') when it belongs to no measure. Campaign: v68lim<id>_<size>c; continued runs: c130<id>_<size>cr."""
    if chain_label(tag): return chain_label(tag)
    for pat, code, txt in _CASES:
        if re.match(pat, tag): return code, txt
    m = re.match(r"(v68lim|c130)(\w+?)_([\dp]+)c", tag)
    if m:
        sid, size = m.group(2), m.group(3).replace("p", ".")
        for pat, code, txt in _CODES:
            k = re.match(pat, sid)
            if not k: continue
            if "{d}" in txt: d = k.group(1); txt = txt.format(d="0." + d[1:] if d.startswith("0") and len(d) > 1 else d)
            v = float(size)
            q = "" if code in ("Base", "C1") else f": {v:g} p.u." if code in ("P5", "P5a") else f": {v:g} s" if code == "P5c" else f": {v:,.0f} MW" if code == "P6b" else f": {v:,.0f} Mvar"
            return code, txt + q
    for pat, code, txt in _CHAINS:
        if not re.match(pat, tag): continue
        rest = tag[re.match(pat, tag).end():]
        sh = re.match(r"([SN])(\d\d)", rest) if code in ("GFM", "P1") else None
        if sh: txt += f", {sh.group(2)} % of capacity" + (" outside the south" if sh.group(1) == "N" else ""); rest = rest[3:]
        elif rest.startswith("gU"): txt += ", nothing forced"
        q_ = re.match(r"s(\d{3,4})", rest) if code == "P10" else None
        if q_: txt += f", {int(q_.group(1)):,} Mvar of reactors"
        return code, txt
    return ("SLD", "Readable model") if "sld" in tag.lower() else ("", "")

def requeued():
    """paper 2026-12-31: {refused case: state} for cases with a newer job (file written after the refusal) still waiting or running."""
    import queue_waiting as q, refused
    R = refused.load(); wait = set(q.waiting()); out = {}
    for f in glob.glob(q.B + "/queue.d/*.txt"):
        for l in open(f, encoding="utf-8", errors="replace"):
            m = re.match(r"(\w+) *\|.*v112_run\.py (g|c0) (\w+?)(?:@(\w+))? ", l)
            if not m: continue
            i, cmd, code, size = m.groups(); rung = "_" + size if size else ""; tag = "_0" if code[-1].isdigit() else "0"
            names = [f"v112{code}{rung}ge"] if cmd == "g" else [f"v112{code}{rung}{tag}C", f"v112p2{code}{tag}{rung}"]
            log = f"{q.B}/{os.path.splitext(os.path.basename(f))[0]}.log"
            ev = re.findall(rf" (start|end|skip) +{i}\b", open(log, encoding="utf-8", errors="replace").read()) if os.path.exists(log) else []
            for n in names:
                if n in R and os.path.getmtime(f) > R[n]["t"] and (i in wait or ev[-1:] == ["start"]):
                    out[n] = "requeued, running" if ev[-1:] == ["start"] else "requeued, waiting for a slot"
    return out

def queue_alerts():                                     # S36 sec 155: unreadable queue job files, shown on top of the page
    try:
        import queue_check
        import refused                                            # paper 2026-12-30: cases refused by a check, until a later build log passes
        no = [f"{n}: REFUSED at {time.strftime('%H:%M', time.localtime(x['t']))}, not retried ({x['why']})" for n, x in sorted(refused.load().items()) if time.time() - x["t"] < 86400 and n not in requeued()]
        return [f"{n}: {m}" for n, m in queue_check.problems()] + no
    except Exception as e: return [f"queue check failed: {e}"]


def runs(filtered=True):
    now = time.time(); res = []; lv = live_tags()
    for log in [l for r in run_roots() for l in glob.glob(os.path.join(r, "*", "run.log"))]:
        try:                                                 # a run folder may be deleted while scanning
            w_ = re.search(r"^work: (.+)$", open(log, encoding="utf-8", errors="replace").read(), re.M)
            o_ = os.path.join(w_.group(1).strip(), "v2.gf81_x86", "v2_01.out") if w_ else ""
            last_ = max(os.path.getmtime(log), os.path.getmtime(o_) if o_ and os.path.exists(o_) else 0)
            if now - last_ > 3600 * a.hours and os.path.basename(os.path.dirname(log)) not in BEST: continue        # a long run writes its .out, not its run.log
            tag = os.path.basename(os.path.dirname(log)); txt = open(log, encoding="utf-8", errors="replace").read(); t0 = os.path.getctime(log)
        except OSError:
            continue
        dur = re.search(r"'time_duration': ([\d.]+)", txt); dur = float(dur.group(1)) if dur else None
        me = re.search(r"run ([\d.]+) -> ([\d.]+) s", txt)          # snapshot restart: end time, not added length
        if me: dur = float(me.group(2))
        snap = re.search(r"'SnapTime': '?([\d.]+)", txt)
        w = re.search(r"^work: (.+)$", txt, re.M)
        work = w.group(1).strip() if w else (os.path.join(WORK, tag) if os.path.isdir(os.path.join(WORK, tag))
                                             else os.path.join(WORK, "v2sld" if tag.startswith("sld") else "v2"))
        st = re.search(r"^start: (\d+)", txt, re.M)               # run_v2 start time (a rewritten run.log keeps its ctime)
        out = os.path.join(work, "v2.gf81_x86", "v2_01.out"); t0 = float(st.group(1)) if st else os.path.getctime(log)
        ts = last_t(out) if os.path.exists(out) and os.path.getmtime(out) > t0 else None
        age = now - os.path.getmtime(out) if ts is not None else None
        if "BUILD ERRORS" in txt or "RUN FAILED" in txt or "Traceback" in txt: state = "failed"
        elif "run done" in txt or "record kept, run counts as finished" in txt: state = "done"   # collapse stop: PSCAD did not quit cleanly
        elif lv is not None and tag not in lv: state = "stopped"          # process gone without an end line (killed)
        elif ts is not None: state = "stalled?" if age > 300 else "running"
        else:                                                         # S36 sec 85 (owner): run_v2 waits for a solver slot before it builds;
            lastl_ = [l for l in txt.splitlines() if l.strip()][-1:]      # say "waiting" (with the minutes) instead of "building"
            state = "waiting" if lastl_ and "waiting for a free slot" in lastl_[0] else "building"
            if "built ahead: waiting" in txt and "solver slot taken after" not in txt: state = "waiting"   # S36 sec 96: built ahead, not started
        why = ""
        m = re.search(r"(RUN FAILED: .*|BUILD ERRORS:.*|\w+Error: .*)", txt)
        if m: why = m.group(1)[:160]
        if state == "stopped" and not why: why = stop_reason(tag)
        if state == "waiting": why = re.sub(r"^\d\d:\d\d:\d\d\s*", "", lastl_[0].strip())[:120]
        if state == "waiting" and "built ahead: waiting" in txt: why = "built, waiting for a slot"   # "8 solver slots busy ...: waiting for a free slot (30 min)"
        if tag.startswith("qlagdef"): state, why = "done", "Load test, not a measure run: old snapshot not usable"   # paper 2026-12-27: an expected stop
        try: ov = json.load(open(os.path.join(os.path.dirname(os.path.dirname(log)), "_dashboard_state.json"))).get(tag)   # hand-set queue place / paused
        except Exception: ov = None
        if ov and state in ("stopped", "waiting", "building"):
            state, why = ov["state"], ov["why"]
            try:
                if ov.get("after") and "solver slot taken" in open(os.path.join(os.path.dirname(os.path.dirname(log)), ov["after"], "run.log"), errors="ignore").read(): why = ov["then"]
            except OSError: pass
        wall = (os.path.getmtime(log) if state in ("done", "failed", "stopped") else now) - t0
        # S34 sec 128: speed from the run's own progress. Snapshot restarts start at t_from (not 0), and the build and any
        # slow early phase (CPU collisions, sec 118) must not count: rate over the last 10 min of samples, else since start
        t_from = float(me.group(1)) if me else 0.0
        spd = None
        if ts is not None:
            H = _HIST.setdefault(tag, []); H.append((now, ts)); H[:] = [h for h in H if now - h[0] < 900]
            old_ = next((h for h in H if now - h[0] <= 600), None)
            if old_ and now - old_[0] >= 60 and ts > old_[1]: spd = (now - old_[0]) / (ts - old_[1])
            elif ts > t_from: spd = wall / (ts - t_from)
        eta = spd * (dur - ts) if (spd and dur and ts is not None and state == "running") else None
        lb_ = label(tag)
        if os.path.exists(os.path.join(os.path.dirname(log), "SCREENING_ONLY")): lb_ = (lb_[0] or "TOOL", (lb_[1] or tag) + " (screening only)")   # owner 2026-12-28
        if lb_[0] and lb_[0] != "SLD":                    # paper 2026-12-27: the stage, from the run's own start and end (report time r = t - 12)
            lb_ = (lb_[0], lb_[1] + (f" (r {round(float(me.group(1)) - 12)}-{round(dur - 12)})" if me and dur else " (preparation)"))
        res.append(dict(tag=tag, tfrom=float(me.group(1)) if me else 0.0, code=lb_[0], what=lb_[1], state=state, t=ts, dur=dur, snap=float(snap.group(1)) if snap else None, age=age, wall=wall,
                        spd=spd, eta=eta, why=why, start=time.strftime("%H:%M", time.localtime(t0)), work=work, t0=t0,
                        tend=os.path.getmtime(log)))
    if filtered:
        hid = hidden()
        def keep(r):
            if hid.get(r["tag"]) == r["t0"]: return False                   # cleared (same run instance)
            if r["tag"] in BEST: return True                                # never ages off; Clear finished hides it (owner 2026-12-30)
            if r["state"] == "done": return now - r["tend"] < 60 * a.done_min
            if r["state"] == "stopped": return (now - r["tend"] < 60 * a.done_min
                                                and not any(o["work"] == r["work"] and o["t0"] > r["t0"] for o in res))
            if r["state"] == "failed": return not any(o["work"] == r["work"] and o["t0"] > r["t0"] for o in res)
            return True
        res = [r for r in res if keep(r)]
    started = [r["t0"] for r in res if "t0" in r]
    for bl in glob.glob(os.path.join(WORK, "*", "build_v2.log")) + glob.glob(os.path.join(WORK, "*", "*", "build_v2.log")):
        if now - os.path.getmtime(bl) < 600 and not any(s > os.path.getmtime(bl) for s in started):
            last = open(bl, encoding="utf-8", errors="replace").read().strip().split("\n")[-1][:120]
            res.append(dict(tag="generating " + os.path.basename(os.path.dirname(bl)), state="generating", t=None, dur=None,
                            snap=None, age=now - os.path.getmtime(bl), wall=None, spd=None, eta=None,
                            why=last, start="–"))
    order = {"running": 0, "stalled?": 0, "building": 1, "waiting": 1, "generating": 1, "failed": 2, "paused": 3, "stopped": 3, "done": 3}
    return sorted(res, key=lambda r: (order.get(r["state"], 9), -(r["wall"] or 0)))

PAGE = r"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>PSCAD runs</title>
<style>
:root{--bg:#f6f7f9;--card:#fff;--fg:#1d2330;--mut:#6b7280;--bar:#e5e7eb;--run:#2563eb;--ok:#16a34a;--bad:#dc2626;--warn:#d97706}
@media (prefers-color-scheme:dark){:root{--bg:#111318;--card:#1a1d24;--fg:#e5e7eb;--mut:#9ca3af;--bar:#2a2f3a}}
body{margin:0;padding:16px;background:var(--bg);color:var(--fg);font:14px/1.4 system-ui,Segoe UI,sans-serif}
h1{font-size:18px;margin:0 0 4px}.sub{color:var(--mut);margin-bottom:14px}
.card{background:var(--card);border-radius:10px;padding:12px 14px;margin-bottom:10px;box-shadow:0 1px 2px rgba(0,0,0,.08)}
.top{display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap}.tag{font-weight:600;font-family:Consolas,monospace}
.st{font-size:12px;font-weight:600;padding:1px 8px;border-radius:99px;color:#fff}
.bar{position:relative;height:12px;background:var(--bar);border-radius:6px;margin:8px 0 6px;overflow:hidden}
.fill{height:100%;border-radius:6px}.snap{position:absolute;top:0;width:2px;height:100%;background:var(--fg);opacity:.5}
button{font:12px system-ui;border:1px solid var(--bar);background:var(--card);color:var(--fg);border-radius:6px;padding:2px 9px;cursor:pointer}
.x{margin-left:6px;padding:0 7px}.hdr{display:flex;align-items:center;gap:10px}
.sbar{display:grid;grid-template-columns:64px 1fr 150px;gap:8px;align-items:center;font-size:13px;margin:2px 0}
.crow{display:grid;grid-template-columns:repeat(auto-fill,minmax(118px,1fr));gap:8px;margin:6px 0 10px}
.core{position:relative;border-radius:8px;padding:6px 8px 12px;min-height:58px;border:2px solid var(--bar);overflow:hidden;font-size:12px}
.core.P{border-color:#2563eb}.core.E{border-color:#0d9488;border-style:dashed}.core.bad{border-color:var(--bad);border-style:solid;background:rgba(220,38,38,.08)}
.core.warn{border-color:var(--warn);border-style:solid}.core .cl{color:var(--mut);font-size:11px;display:flex;justify-content:space-between}
.core .jn{font-weight:600;font-family:Consolas,monospace;font-size:13px;margin-top:2px}.core .idle{color:var(--mut);margin-top:6px}
.core .ld{position:absolute;left:0;bottom:0;height:5px}.bd{font-size:10px;font-weight:700;padding:0 5px;border-radius:99px;color:#fff;margin-left:4px}
.bd.L{background:#7c3aed}.bd.S{background:#64748b}.ch{font-size:12px;font-weight:600;margin-top:4px}.ch.P{color:#2563eb}.ch.E{color:#0d9488}
.sbar .bar{margin:0}
@media (max-width:640px){body{padding:10px}.card{padding:10px 11px}.crow{grid-template-columns:repeat(2,1fr);gap:7px}
 .crow.E{grid-template-columns:repeat(3,1fr)}.core{min-height:64px;font-size:12px}.core .jn{font-size:14px}.core .ld{height:6px}
 .bar{height:16px}.sbar{grid-template-columns:58px 1fr}.sbar>span:last-child{grid-column:1/-1;color:var(--mut);font-size:12px;margin:-2px 0 4px}
 .meta{gap:4px 12px}.tag{font-size:15px}h1{font-size:17px}}.meta{color:var(--mut);font-size:12px;display:flex;gap:14px;flex-wrap:wrap}.why{color:var(--bad);font-size:12px;margin-top:4px}
.ms{display:flex;height:14px;gap:2px;margin:8px 0 6px}.ms i{flex:1;border-radius:3px}
.mg{columns:260px;column-gap:20px;margin-top:4px}.mr{break-inside:avoid}.mc h3{break-after:avoid}.mc h3{font-size:12px;margin:6px 0 2px;display:flex;gap:6px;align-items:center}
.mc h3 i,.lg i{width:10px;height:10px;border-radius:3px;display:inline-block}.mr{display:grid;grid-template-columns:42px 1fr auto;gap:2px 8px;align-items:center;padding:3px 0;border-top:1px solid var(--bar);font-size:13px}
.mr code{font:600 12px Consolas,monospace;color:var(--mut)}.mr small{grid-column:2/-1;color:var(--mut);font-size:12px;line-height:1.3}
.pp{display:flex;gap:2px;align-items:center;font-size:12px;color:var(--mut)}.pp i{width:7px;height:7px;border-radius:50%;border:1px solid var(--mut)}.pp i.d{background:var(--fg);border-color:var(--fg)}.pp i.r{border-color:var(--run);background:var(--run)}
.pp span{margin-left:4px}.inv{font-style:normal;font-size:11px;font-weight:600;color:var(--bad);border:1px solid var(--bad);border-radius:4px;padding:0 4px;margin-right:5px;white-space:nowrap}.nx{font-size:13px;margin-top:8px}.nx b{color:var(--mut);font-weight:600}
.nl{font:700 13px Consolas,monospace;background:var(--bad);color:#fff;border-radius:5px;padding:0 6px;margin-right:4px}.cd{font:700 13px Consolas,monospace;border:1px solid var(--run);color:var(--run);border-radius:5px;padding:0 6px;margin-right:4px}.rl{font-weight:600;font-size:14px;min-width:0}.tg{font:400 12px Consolas,monospace;color:var(--mut);margin-left:6px;overflow-wrap:anywhere}
details{margin-top:8px;border-top:1px solid var(--bar);padding-top:6px}summary{cursor:pointer;font-size:13px;line-height:1.7}summary i{width:10px;height:10px;border-radius:3px;display:inline-block;margin-right:6px}summary code{font:600 12px Consolas,monospace;color:var(--mut);margin-left:6px}
.big{font-size:18px}.tot{display:flex;height:14px;background:var(--bar);border-radius:7px;overflow:hidden;margin:8px 0 6px}.tot i{display:block}
#fine h4{font-size:12px;margin:10px 0 2px}.fg{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,400px),1fr));gap:0 20px}.fr{display:grid;grid-template-columns:38px 1fr auto;gap:8px;align-items:baseline;padding:4px 0;border-top:1px solid var(--bar);font-size:13px}
.fr code{font:600 12px Consolas,monospace;color:var(--mut)}.fr small{display:block;color:var(--mut);font-size:12px;line-height:1.3}.fc{font-size:12px;white-space:nowrap}.fc i{width:8px;height:8px;border-radius:50%;display:inline-block;margin-right:5px}
</style></head><body><div class="hdr"><h1>PSCAD runs</h1><button onclick="post('/clear')" title="hide every done / failed / stopped run">Clear finished</button></div><div id="rq" class="meta" hidden></div><div class="card" id="qalert" hidden style="border-color:var(--bad);color:var(--bad)"></div><div class="card" id="meas"><div class="meta">loading…</div></div><div class="card" id="fine" hidden></div><div class="card" id="opt" hidden></div><div class="card" id="cores" hidden></div><div class="card" id="sys"><div class="meta">loading…</div></div><div class="sub" id="sub">loading…</div><div id="list"></div>
<script>
const C={running:'var(--run)',done:'var(--ok)',failed:'var(--bad)','stalled?':'var(--warn)',stopped:'var(--mut)',paused:'var(--mut)',building:'var(--mut)',waiting:'var(--warn)',generating:'var(--mut)'};
const f=(s)=>s==null?'–':s<90?s.toFixed(0)+' s':s<5400?(s/60).toFixed(0)+' min':(s/3600).toFixed(1)+' h';
const MS=[['works','Prevents the collapse','var(--ok)'],['unclear','Tested, not settled yet','var(--warn)'],['fails','Does not prevent it','var(--bad)'],['running','First test running','var(--run)'],['todo','Not started','var(--bar)']];
const esc=(t)=>String(t??'').replace(/&/g,'&amp;').replace(/</g,'&lt;');
function meas(M){const e=document.getElementById('meas');if(!M||!M.measures){e.innerHTML='<b>Prevention measures</b> <span class="meta">no progress file</span>';return}
 const A=M.measures,by=k=>A.filter(m=>m.status==k),tried=A.length-by('running').length-by('todo').length;
 const pips=m=>{const n=Math.max(m.need,m.done+(m.running||0));return `<span class="pp" title="${m.done} tests done, ${m.running||0} running, ${n} planned">`+Array.from({length:n},(_,i)=>`<i class="${i<m.done?'d':i<m.done+(m.running||0)?'r':''}"></i>`).join('')+`<span>${m.done}/${n}</span></span>`};
 const F=(M.fine||[]).flatMap(g=>g.rows),sum=(L,q)=>L.reduce((n,m)=>n+q(m),0),open=F.filter(x=>x.state!="checked"),D=sum(A,m=>m.done),T=D+sum(A,m=>Math.max(0,m.need-m.done))+open.length,Rn=sum(A,m=>m.running||0)+open.filter(x=>x.state=="running").length;const H=`<div class="top"><b class="big">All runs: ${D} of ${T} done</b><span class="meta">analysed ${esc(M.updated)}</span></div>`+`<div class="tot" title="${D} done, ${Rn} running, ${T-D-Rn} planned"><i style="width:${100*D/T}%;background:var(--ok)"></i><i style="width:${100*Rn/T}%;background:var(--run)"></i></div>`+`<div class="meta"><span>${D} done and checked</span><span>${Rn} running</span><span>${T-D-Rn} planned or waiting</span></div>`+`<div class="top" style="margin-top:12px"><b>Prevention measures: ${tried} of ${A.length} tried</b></div>`+
 `<div class="ms">${MS.map(([k,l,c])=>by(k).map(m=>`<i style="background:${c}" title="${esc(m.name)}: ${l}"></i>`).join('')).join('')}</div>`+
 (()=>{const row=m=>`<div class="mr"><code>${esc(m.code)}</code><span>${esc(m.name)}</span>${pips(m)}${m.note||m.invalid?`<small>${m.invalid?`<em class="inv" title="Not counted, must be repeated">${m.invalid} invalid</em>`:''}${esc(m.note)}</small>`:''}</div>`;
  const hd=(k,l,c)=>`<h3><i style="background:${c}"></i>${l} (${by(k).length})</h3>`,dec=['works','fails'],G=MS.filter(([k])=>by(k).length);
  return `<div class="mg">${G.filter(([k])=>!dec.includes(k)).map(([k,l,c])=>`<div class="mc">${hd(k,l,c)}${by(k).map(row).join('')}</div>`).join('')}</div>`+
   G.filter(([k])=>dec.includes(k)).map(([k,l,c])=>fold('m'+k,`<i style="background:${c}"></i><b>${l} (${by(k).length})</b> ${by(k).map(m=>`<code title="${esc(m.name)}">${esc(m.code)}</code>`).join(' ')}`,`<div class="mg">${by(k).map(row).join('')}</div>`)).join('')})()+
 `<div class="nx"><b>Now</b> ${esc(M.now)}</div><div class="nx" style="margin-top:2px"><b>Next</b> ${esc(M.next)}</div>`+
 `<div class="meta" style="margin-top:6px"><span>Dots = tests: filled done, blue running, empty still planned. Red label = invalid tests, not counted and repeated</span></div>`;put(e,H)}
const FS={running:['var(--run)','running'],waiting:['var(--warn)','waiting for a slot'],between:['var(--run)','next stage waits'],finished:['var(--warn)','finished, being checked'],stopped:['var(--bad)','stopped, to be repeated'],planned:['var(--mut)','planned']};
const RS={holds:['var(--ok)','holds'],fails:['var(--bad)','fails'],open:['var(--warn)','not settled']};
function fine(M){const G=M&&M.fine,e=document.getElementById('fine');e.hidden=!G;if(!G)return;const A=G.flatMap(g=>g.rows),n=k=>A.filter(x=>x.state==k).length;
 const chip=x=>{const c=x.result?RS[x.result]:FS[x.state];let t=c[1];if(x.state=='running')t=(x.n>1?`stage ${x.stage} of ${x.n}, `:'')+`${x.pct} %`+(x.eta!=null?`, ${f(x.eta)} left`:'');if(x.state=='between')t=`stage ${x.stage} of ${x.n} done`;
  return `<span class="fc"><i style="background:${c[0]}"></i>${t}</span>`};
 const H=`<div class="top"><b>Fine tuning: ${n('checked')} of ${A.length} runs checked</b><span class="meta">${n('running')} running · ${n('finished')} being checked · ${n('planned')+n('waiting')} planned or waiting</span></div>`+
 (()=>{const row=x=>`<div class="fr"><code>${esc(x.code)}</code><span>${esc(x.what)}${x.note?`<small>${esc(x.note)}</small>`:''}</span>${chip(x)}</div>`,ord={running:0,waiting:1,between:1,finished:2,stopped:3,planned:4};
  return G.map(g=>{const L=g.rows.filter(x=>x.state!='checked').sort((p,q)=>ord[p.state]-ord[q.state]);return L.length?`<h4>${esc(g.title)}</h4>${g.note?`<div class="meta">${esc(g.note)}</div>`:''}<div class="fg">${L.map(row).join('')}</div>`:''}).join('')+
   (n('checked')?fold('fchk',`<b>Checked runs (${n('checked')})</b>`,`<div class="fg">${A.filter(x=>x.state=='checked').map(row).join('')}</div>`):'')})();put(e,H)}
const OPN={};const put=(e,h)=>{const c=h.replace(/<details open/g,'<details ');if(e.dataset.h!==c){e.dataset.h=c;e.innerHTML=h}};const fold=(k,head,body)=>`<details ${OPN[k]?'open':''} ontoggle="OPN['${k}']=this.open"><summary>${head}</summary>${body}</details>`;
const FIN=['done','failed','stopped'];
async function post(u){try{await fetch(u,{method:'POST'})}catch(e){}tick()}
const lvl=(v)=>v>=90?'var(--bad)':v>=75?'var(--warn)':'var(--ok)';
const sb=(lab,v,txt)=>`<div class="sbar"><span>${lab}</span><div class="bar"><div class="fill" style="width:${v}%;background:${lvl(v)}"></div></div><span>${txt}</span></div>`;
async function tick(){try{const J=await (await fetch('/api')).json();const r=J.runs;const S=J.sys;const AL=J.alerts||[];const rq=document.getElementById('rq'),RQ=J.requeued||[];rq.hidden=!RQ.length;rq.textContent=RQ.join(' · ');const qa=document.getElementById('qalert');qa.hidden=!AL.length;qa.innerHTML='<b>Queue alert: these jobs will not start</b><br>'+AL.map(x=>x.replace(/</g,'&lt;')).join('<br>');const O=J.opt||[];document.getElementById('opt').hidden=!O.length;document.getElementById('opt').innerHTML='<b>Offline dip optimizers</b>'+(O.length?O.map(o=>`<div class="meta"><span>${o.tag}</span><span>stage ${o.stage}${o.finished?' · finished':''}</span><span>${o.done} runs (${o.failed} failed)</span><span>base J ${o.baseJ==null?'–':o.baseJ.toFixed(2)}</span><span>best J ${o.bestJ==null?'–':o.bestJ.toFixed(2)} · MAD ${o.bestmad} kV · ${o.best}</span><span>updated ${f(o.age)} ago</span></div>`).join(''):'<div class="meta">none</div>');
 meas(J.measures);fine(J.measures);const K=J.cores;document.getElementById('cores').hidden=!K;if(K){const C=K.cores,freeP=C.some(c=>c.fast&&!c.jobs.length),shortP=C.some(c=>c.fast&&c.jobs.some(j=>j.short));
  const box=c=>{const n=c.jobs.length,lr=n==1&&!c.jobs[0].short;const cls=n>1?'bad':(!c.fast&&lr&&(freeP||shortP))?'warn':(c.fast?'P':'E');
   const tip=n>1?'SHARED: '+n+' solvers on one core':cls=='warn'?'long run on efficiency core while a performance core is free or holds a short run':'';
   return `<div class="core ${cls}" title="${tip}"><div class="cl"><span>core ${c.core} · cpu ${2*c.core}/${2*c.core+1}</span><span>${c.load}%</span></div>`+
   (n?c.jobs.map(j=>`<div class="jn">${j.name}<span class="bd ${j.short?'S':'L'}">${j.short?'short':'long'}</span></div><div class="cl"><span>${j.r!=null?'r '+j.r:''}</span><span>${f(j.age)}</span></div>`).join(''):'<div class="idle">idle</div>')+
   `<div class="ld" style="width:${c.load}%;background:${lvl(c.load)}"></div></div>`};
  const P=C.filter(c=>c.fast),E=C.filter(c=>!c.fast),nb=C.filter(c=>c.jobs.length>1).length;
  document.getElementById('cores').innerHTML=`<b>Cores</b> <span class="meta" style="display:inline">${C.filter(c=>c.jobs.length).length}/${C.length} physical cores busy${nb?` · <b style="color:var(--bad)">${nb} shared</b>`:''}${K.loose.length?` · <b style="color:var(--bad)">${K.loose.length} unpinned: ${K.loose.map(j=>j.name).join(', ')}</b>`:''}</span>`+
   `<div class="ch P">Performance · Zen 5 (${P.filter(c=>c.jobs.length).length}/${P.length} busy)</div><div class="crow">${P.map(box).join('')}</div>`+
   `<div class="ch E">Efficiency · Zen 5c (${E.filter(c=>c.jobs.length).length}/${E.length} busy)</div><div class="crow E">${E.map(box).join('')}</div>`+
   `<div class="meta"><span><span class="bd L">long</span> stage A/B</span><span><span class="bd S">short</span> stage C</span><span style="color:var(--bad)">red = shared core</span><span style="color:var(--warn)">amber = long run should be on a performance core</span></div>`}
 if(S)document.getElementById('sys').innerHTML=sb('CPU',S.cpu,`${S.cpu.toFixed(0)} % of ${S.ncpu} threads`)+sb('Memory',S.mem,`${S.mem_used} / ${S.mem_tot} GB (${S.mem.toFixed(0)} %)`)
  +`<div class="meta"><span>${S.solvers} PSCAD solvers</span><span>${S.pscad} PSCAD instances</span><span>${S.twin} twin jobs</span></div>`;
 const sub=document.getElementById('sub');sub.textContent=`${r.filter(x=>x.state=='running').length} running · disk C: ${J.free_gb} GB free · updated ${new Date().toLocaleTimeString()}`;sub.style.color=J.free_gb<15?'var(--bad)':'';
 document.getElementById('list').innerHTML=r.map(x=>{const p=(x.t!=null&&x.dur)?Math.min(100,100*x.t/x.dur):(x.state=='done'?100:0);
 return `<div class="card"><div class="top"><span class="rl">${x.code?`<b class="cd">${esc(x.code)}</b> ${esc(x.what)} `:'<b class="nl">NO LABEL</b> '}<span class="${x.code?'tg':'tag'}">${x.tag}</span></span><span><span class="st" style="background:${C[x.state]||'gray'}">${x.state}</span>${FIN.includes(x.state)&&x.t0?`<button class="x" title="hide this run" onclick="post('/hide?tag=${encodeURIComponent(x.tag)}&t0=${x.t0}')">×</button>`:''}</span></div>
 <div class="bar"><div class="fill" style="width:${p}%;background:${C[x.state]||'gray'}"></div>${x.snap&&x.dur?`<div class="snap" style="left:${100*x.snap/x.dur}%" title="snapshot"></div>`:''}</div>
 <div class="meta"><span>${x.t!=null?x.t.toFixed(2):'–'} / ${x.dur??'–'} s simulated (${p.toFixed(0)} %)</span><span>started ${x.start}</span><span>wall ${f(x.wall)}</span>
 <span>${x.spd?x.spd.toFixed(0)+' s wall per sim s':''}</span><span>${x.eta!=null?'ETA '+f(x.eta):''}</span><span>${x.age!=null&&x.state!='done'?'last write '+f(x.age)+' ago':''}</span></div>
 ${x.why?`<div class="why" style="${x.state=='failed'?'':'color:var(--mut)'}">${x.why.replace(/</g,'&lt;')}</div>`:''}</div>`}).join('')||'<div class="sub">no runs in the last hours</div>';
}catch(e){document.getElementById('sub').textContent='dashboard server not reachable'}}
tick();setInterval(tick,5000);
</script></body></html>"""

def opts(filtered=True):                                          # S34c sec 110: offline dip optimizers (dip_opt.py logs)
    out = []
    live = set()                                                 # S34 sec 162: tags with a running dip_opt (others quiet > 30 min = stale, clearable)
    try:
        import psutil
        for pr in psutil.process_iter(["cmdline"]):
            cl = pr.info["cmdline"] or []
            for k, c in enumerate(cl):
                if "dip_opt.py" in c and k + 1 < len(cl): live.add(cl[k + 1])
    except Exception: pass
    for f in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs_s34", "opt_*.txt"))):
        tag = os.path.basename(f)[4:-4]
        if "_" in tag: continue
        if filtered and hidden().get("opt:" + tag) == os.path.getmtime(f): continue   # cleared and unchanged since
        L = open(f, encoding="utf-8", errors="replace").read().splitlines()
        rows = [l for l in L if (" J " in l or "FAILED" in l) and not l.startswith("#") and "TOP" not in l]
        def J(l):
            try: return float(l.split(" J ")[1].split()[0])
            except Exception: return 1e9
        res = [l for l in rows if "FAILED" not in l]
        best = min(res, key=J) if res else ""
        base = next((l for l in rows if l.startswith("R0 ")), "")
        out.append(dict(tag=tag, done=len(rows), failed=sum("FAILED" in l for l in rows), stage=2 if any(l.startswith("# stage 1 done") for l in L) else 1,
                        finished=any(l.startswith("# TOP") for l in L) or (tag not in live and time.time() - os.path.getmtime(f) > 1800), baseJ=J(base) if base else None, bestJ=J(best) if best else None,
                        best=" ".join(best.split()[:2])[:90] if best else "", bestmad=(best.split(" MAD ")[1].split()[0] if " MAD " in best else ""),
                        age=round(time.time() - os.path.getmtime(f)), mtime=os.path.getmtime(f)))
    try:                                                         # S34 sec 160 (owner): twin overshoot screens (os_screen.py) and benches
        import psutil
        run = {}
        for pr in psutil.process_iter(["cmdline"]):
            cl = pr.info["cmdline"] or []
            if any("os_screen.py" in c for c in cl):
                i = [k for k, c in enumerate(cl) if "os_screen.py" in c][0]
                if i + 1 < len(cl): run[cl[i + 1]] = True
        D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs_s34")
        tags = set(run) | {os.path.basename(f)[3:-4] for f in glob.glob(os.path.join(D, "os_*.txt")) if "_" not in os.path.basename(f)[3:-4]
                           and open(f, encoding="utf-8", errors="replace").readline().startswith("# os_screen")}
        for tag in sorted(tags):
            f = os.path.join(D, f"os_{tag}.txt")
            if filtered and os.path.exists(f) and hidden().get("opt:os:" + tag) == os.path.getmtime(f): continue
            rows = []
            if os.path.exists(f):
                for l in open(f, encoding="utf-8", errors="replace"):
                    p_ = l.split()
                    if len(p_) > 6 and not l.startswith("#") and p_[0] != "name" and p_[1] != "FAILED":
                        try: rows.append((p_[0], float(p_[2]), float(p_[4]), float(p_[6]), " ".join(p_[10:])[:70]))
                        except Exception: pass
            best = min(rows, key=lambda x: x[1]) if rows else None
            nd = len(glob.glob(os.path.join(os.path.dirname(D), "dumps", f"os_{tag}_*.npz")))
            out.append(dict(tag="os:" + tag, done=len(rows) or nd, failed=0, stage=1, finished=bool(rows) and tag not in run,
                            baseJ=None, bestJ=(best[3] if best else None),
                            best=(f"{best[0]}: post {best[1]:+.1f} / SW {best[2]:+.1f} kV  {best[4]}" if best else ("running" if tag in run else "")),
                            bestmad="", age=round(time.time() - os.path.getmtime(f)) if os.path.exists(f) else 0,
                            mtime=os.path.getmtime(f) if os.path.exists(f) else time.time()))
    except Exception: pass
    return out
def sysstat():                                      # owner request (S31 sec 81): CPU / memory on every refresh
    import psutil
    getattr(psutil.process_iter, "cache_clear", lambda: None)()   # S35 sec 15: psutil >= 6 caches process_iter across calls; a stale entry hid a live solver (7 running, 6 shown)
    vm = psutil.virtual_memory(); nproc = {"v2.exe": 0, "Pscad.exe": 0, "twin": 0}
    for pr in psutil.process_iter(["name", "cmdline"]):
        try:
            n = pr.info["name"] or ""
            if n in ("v2.exe", "Pscad.exe"): nproc[n] += 1
            elif n.startswith("python") and any(("rms_replay" in c) or ("fullnet_swing" in c) for c in (pr.info["cmdline"] or [])): nproc["twin"] += 1   # sec 160: fullnet_swing twin runs too
        except Exception: pass
    return dict(cpu=psutil.cpu_percent(interval=0.3), ncpu=psutil.cpu_count(), mem=vm.percent, mem_used=round(vm.used / 2**30, 1),
                mem_tot=round(vm.total / 2**30, 1), solvers=nproc["v2.exe"], pscad=nproc["Pscad.exe"], twin=nproc["twin"])

SHORT = ("make_stagec", "relay_report_thr", "approach_b_next", "emergent")   # same rule as affinity_guard.py (sec 120)
NFAST = 4                                            # Zen 5 = physical cores 0-3 (logical 0-7), Zen 5c = 4-11 (logical 8-23)


_PY = {}                                             # (pid, create time) -> command line of the solver's python parent
def cores():                                         # owner request (S34 sec 121): which physical core runs which solver
    import psutil
    getattr(psutil.process_iter, "cache_clear", lambda: None)()   # S35 sec 15 (see sysstat)
    load = psutil.cpu_percent(interval=0.3, percpu=True); nphys = len(load) // 2
    C = [dict(core=k, fast=k < NFAST, load=round(max(load[2 * k], load[2 * k + 1])), jobs=[]) for k in range(nphys)]
    loose = []
    for pr in psutil.process_iter(["name"]):                                   # S36: exe / create_time only for solvers (all 850 processes cost ~4.5 s)
        if (pr.info["name"] or "").lower() != "v2.exe": continue
        try:
            aff = pr.cpu_affinity(); exe = pr.exe() or ""; ct = pr.create_time()
            kp = (pr.pid, ct)                              # S36: the parent walk costs ~0.5 s per solver; cache it per process
            if kp not in _PY: _PY[kp] = next((" ".join(q.cmdline()) for q in pr.parents() if (q.name() or "").lower().startswith("python")), "")
            py = _PY[kp]
        except Exception: continue
        short = any(k in py for k in SHORT) and "--from b1" not in py and "--from a" not in py
        t = last_t(os.path.join(os.path.dirname(exe), "v2_01.out"))
        j = dict(name=os.path.basename(os.path.dirname(os.path.dirname(exe))), pid=pr.pid, short=short,
                 r=None if t is None else round(t - 12, 1), age=round(time.time() - ct))
        if len(aff) == 1: C[aff[0] // 2]["jobs"].append(j)
        else: j["aff"] = len(aff); loose.append(j)
    return dict(cores=C, loose=loose)


def measures(R):                                     # owner 2026-12-25: progress of the prevention measures (hand-written file)
    """R = runs(filtered=False). Fine-tuning rows (owner 2026-12-26): state comes from the live runs of the row's tags (fnmatch patterns, in stage order);
    the outcome is shown only when the hand-written 'result' says so (checked against the raw records), else 'finished, being checked'."""
    import fnmatch
    try:
        M = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "mitigation", "part2", "measures_progress.json"), encoding="utf-8"))
        live = {}                                        # paper 2026-12-27: a measure not yet checked shows its live runs (badge code -> measure; P3F -> P3)
        for r in R:
            if r.get("state") == "running" and r.get("code"):
                c = r["code"].split(",")[0].strip()
                live[c] = live.get(c, 0) + 1
        for m in M.get("measures", []):                  # done, need, checked status and notes stay with the hand-written file
            if m.get("status") in ("todo", "running"):
                n = live.get(m.get("code"), 0); m["running"] = n
                if n: m["status"] = "running"
        for g in M.get("fine", []):
            for x in g["rows"]:
                if x.get("result"): x["state"] = "checked"; continue
                T = x.get("tags") or []; x["state"] = "planned"; x["n"] = len(T)
                for i, p in enumerate(T):
                    hit = sorted((r for r in R if fnmatch.fnmatch(r["tag"], p)), key=lambda r: r["t0"])
                    if not hit: continue
                    r = hit[-1]; st = r["state"]; x["stage"] = i + 1; x["pct"] = max(0, round(100 * (r["t"] - r["tfrom"]) / (r["dur"] - r["tfrom"]))) if r["t"] and r["dur"] and r["dur"] > r["tfrom"] else 0; x["eta"] = r["eta"]
                    x["state"] = "waiting" if st == "waiting" else "running" if st in ("running", "building", "stalled?") else "stopped" if st in ("failed", "stopped") else "finished" if i == len(T) - 1 else "between"
        return M
    except Exception: return None

_MP = [0.0, None]
def progress():                                      # the full run scan costs about 1 s: refresh every 20 s, not every 5 s
    if time.time() - _MP[0] > 20: _MP[:] = [time.time(), measures(runs(filtered=False))]
    return _MP[1]

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        body = json.dumps(dict(runs=runs(), free_gb=round(shutil.disk_usage(WORK).free / 1e9, 1), sys=sysstat(), opt=opts(), measures=progress(), cores=cores() if a.cores else None, alerts=queue_alerts(), requeued=[f"{n}: {m}" for n, m in sorted(requeued().items())])).encode() if self.path.startswith("/api") else PAGE.encode()
        self.send_response(200); self.send_header("Content-Type", "application/json" if self.path.startswith("/api") else "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(body)
    def do_POST(self):                                # Clear finished / hide one run (owner request): only edits HIDDEN
        from urllib.parse import urlparse, parse_qs
        u = urlparse(self.path); q = parse_qs(u.query); hid = hidden(); n = 0
        if u.path == "/clear":
            for r in runs(filtered=False):
                if r["state"] in ("done", "failed", "stopped") and r.get("t0"): hid[r["tag"]] = r["t0"]; n += 1
            for o in opts(filtered=False):                    # S34c sec 114: finished offline optimizers too
                if o["finished"]: hid["opt:" + o["tag"]] = o["mtime"]; n += 1
        elif u.path == "/hide" and "tag" in q and "t0" in q:
            hid[q["tag"][0]] = float(q["t0"][0]); n = 1
        json.dump(hid, open(HIDDEN, "w"))
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers()
        self.wfile.write(json.dumps(dict(hidden=n)).encode())
    def log_message(self, *x): pass

if a.clear:
    hid = hidden(); n = 0
    for r in runs(filtered=False):
        if r["state"] in ("done", "failed", "stopped") and r.get("t0"): hid[r["tag"]] = r["t0"]; n += 1
    json.dump(hid, open(HIDDEN, "w")); print(f"cleared {n} finished/failed/stopped runs"); raise SystemExit(0)
if __name__ == "__main__":                            # run_watch.py imports runs() without starting a server
    print(f"dashboard on http://{a.host}:{a.port}", flush=True)
    ThreadingHTTPServer((a.host, a.port), H).serve_forever()
