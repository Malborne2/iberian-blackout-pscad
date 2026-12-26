r"""Part II limit campaign: keeps the Part II PSCAD slots full without an agent (README.md).

usage: python iberia_eq/pscad/mitigation/part2/part2_campaign.py [--once] [--dry] [--status]
       --once: one cycle; --dry: show what would start, write nothing; --status: print STATUS.md and exit
Every cycle (20 s): finished runs are scored, exported and their raw output deleted; runs that have already collapsed are
stopped; the next runs are chosen from part2_runs.json and handed to the one persistent queue runner (one p2_<run>.txt per run in
its watch folder). It never starts PSCAD itself. It stops and deletes only runs whose name starts with the campaign prefix.

Search per measure and base: the listed sizes first, then the gap between the largest size that fails and the smallest that
prevents the collapse is halved until it is <= tol. If no size prevents it, sizes go up to max.
Outcome at the end time: prevented (tie to France closed, |f - 50| <= 0.5 Hz, no trip in the last 8 s, f and Carmona voltage
flat), collapsed (f < 47.5 Hz or the tie open), unsettled (neither; counted as not prevented and shown).
Files here: state.json, STATUS.md, results.csv, events.log (only lines with WAKE need an agent; part2_wait.sh waits for them).
"""
import argparse, csv, glob, json, os, re, shutil, subprocess, sys, time
import xml.etree.ElementTree as ET
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE)); REPO = os.path.dirname(os.path.dirname(TOOLS))
sys.path.insert(0, TOOLS)
COLLAPSE_HZ, STOP_HZ = 47.5, 47.0
HOLD_WAKE_S, MAX_TRIES = 1800, 3
PERMANENT = r"snap_gate refuses|spec leaves out|REFUSED|FAIL |verify_case.*failed|patch .* failed|set .* failed|ref_check.* failed|No such file|KeyError|SyntaxError|unrecognized arguments"
RESOURCE = r"GB free on C:|No space left|MemoryError|paging file"
LICENCE = r"licen[cs]e|certificate"


def read(p):
    try: return open(p, encoding="utf-8", errors="replace").read()
    except OSError: return ""


def write(p, s):
    """Atomic: a reader never sees half a file."""
    tmp = p + ".tmp"; open(tmp, "w", encoding="utf-8", newline="\n").write(s)
    for _ in range(20):
        try: os.replace(tmp, p); return
        except PermissionError: time.sleep(0.25)
    raise PermissionError(p)


def ps(cmd):
    return subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, text=True).stdout


class Machine:
    """Everything that touches the machine; the test replaces it."""
    def __init__(s, cfg):
        need = [e for e in ("PSCAD_RUNROOT", "PSCAD_RUNS", "PSCAD_QUEUE") if not os.environ.get(e)]
        if need: sys.exit(f"part2_campaign: set {', '.join(need)} (start it with part2_start.sh)")
        s.root, s.runs, s.queue = (os.environ[e] for e in ("PSCAD_RUNROOT", "PSCAD_RUNS", "PSCAD_QUEUE"))
        s.qhome = os.path.dirname(os.path.abspath(s.queue)); s.cfg = cfg; s.low = {}
    now = staticmethod(time.time)
    def free(s):
        o = ps("$o=Get-CimInstance Win32_OperatingSystem; \"$($o.FreePhysicalMemory) $($o.FreeVirtualMemory)\"").split()
        ram, com = (float(x) / 1048576 for x in o) if len(o) == 2 else (99.0, 99.0)
        return {"disk": shutil.disk_usage(s.root).free / 1e9, "ram": ram, "commit": com}
    def solvers(s):
        return subprocess.run(["tasklist", "/FI", "IMAGENAME eq v2.exe"], capture_output=True, text=True).stdout.count("v2.exe")
    def daemons(s):
        out = ps("Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | % { $_.CommandLine }")
        return [d for d in ("queue_runner.py", "run_guard.py", "affinity_guard.py") if d not in out]
    def start_daemons(s):
        c = os.environ.get("PART2_DAEMONS")
        if c: subprocess.run(["C:/Program Files/Git/bin/bash.exe", c], capture_output=True, timeout=120)
    def submit(s, active):
        """One jobs file per run, so a failed run can be withdrawn at once (the runner drops a waiting job whose file is gone)."""
        want = {f"p2_{r['jid']}.txt": r["line"] for r in active}
        for f in glob.glob(os.path.join(s.queue, "p2_*.txt")):
            if os.path.basename(f) not in want: os.remove(f)
        for f, ln in want.items():
            if not os.path.exists(os.path.join(s.queue, f)): write(os.path.join(s.queue, f), "# part2_campaign.py\n" + ln + "\n")
    def ended(s, jid):
        """None while the job waits or runs, else its exit code. A failed job counts as ended at once: the campaign decides about retries."""
        for ln in read(os.path.join(s.qhome, f"p2_{jid}.log")).splitlines():
            m = re.match(r"\S+ +(end|skip|drop) +(\S+?):?(?: |$)(?:exit (-?\d+|\?))?", ln)
            if m and m.group(2) == jid:
                if m.group(1) == "end" and m.group(3) == "?":  # S36 sec 100: adopted job without an exit code: read .rc, else the run log
                    rc = read(os.path.join(s.qhome, f"q_p2_{jid}_{jid}.log.rc")).strip()
                    if rc.lstrip("-").isdigit(): return int(rc)
                    nm = re.sub(r"_\d+$", "", jid)
                    return 0 if "run done:" in read(os.path.join(s.runs, nm + "c", "run.log")) else -1
                return int(m.group(3)) if m.group(1) == "end" and m.group(3) is not None else -1
    def records_gb(s):
        return sum(os.path.getsize(f) for f in glob.glob(os.path.join(s.runs, s.cfg["prefix"] + "*", "v2.npz"))) / 1e9
    def why(s, r):
        return "\n".join(read(p)[-6000:] for p in (os.path.join(s.qhome, f"q_p2_{r['jid']}_{r['jid']}.log"), os.path.join(TOOLS, f"build_{r['name']}.log"),
                                                     os.path.join(TOOLS, f"run_v2_{r['name']}c.out"), os.path.join(s.runs, r["name"] + "c", "run.log")))
    def folder(s, r):
        for d in (os.path.join(s.runs, r["name"] + "c"), os.path.join(s.root, r["name"], "v2.gf81_x86")):
            if glob.glob(os.path.join(d, "v2_*.out")) and os.path.exists(os.path.join(d, "v2.infx")): return d
    def live(s, r):
        """(report time, median Iberian frequency, tie open) from the last complete row of the files that hold them."""
        d = os.path.join(s.root, r["name"], "v2.gf81_x86"); ix = os.path.join(d, "v2.infx")
        try:
            if r["name"] not in s.low:
                k, want = 0, {}
                for a in ET.parse(ix).getroot().iter("Analog"):
                    n = re.sub(r"^Main\(0\)[:\\]", "", a.get("name"))
                    if re.match(r"SyncUnit\(\d+\):Wspd$", n) or n == "BRKFR": want.setdefault(k // 10 + 1, []).append((n, k % 10 + 1))
                    k += int(a.get("dim", "1"))
                s.low[r["name"]] = want
            W, tt, tie = [], [], 0.0
            for f, cols in s.low[r["name"]].items():
                with open(os.path.join(d, f"v2_{f:02d}.out"), "rb") as fh:
                    fh.seek(0, 2); fh.seek(max(0, fh.tell() - 4096)); row = [float(x) for x in fh.read().split(b"\n")[-2].split()]
                tt.append(row[0])
                for n, c in cols:
                    if n == "BRKFR": tie = row[c]
                    else: W.append(row[c] / (2 * np.pi))
            return min(tt) - 12, float(np.median(W)), tie > 0.5
        except (OSError, IndexError, ValueError, ET.ParseError): return None
    def stop(s, r):
        """Stop one campaign run: its make_stagec / stage_variant / run_v2 process tree, by PID."""
        tag = r["name"]
        if not tag.startswith(s.cfg["prefix"]): return
        for ln in ps("Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | % { \"$($_.ProcessId)`t$($_.CommandLine)\" }").splitlines():
            pid, _, cl = ln.partition("\t")
            if re.search(r"(make_stagec|stage_variant|run_v2)\.py", cl) and re.search(rf"\s{re.escape(tag)}c?(\s|$)", cl):
                subprocess.run(["taskkill", "/T", "/F", "/PID", pid], capture_output=True)
    def score(s, r):
        d = s.folder(r)
        te = next((x.get("t_end", s.cfg["t_end"]) for x in s.cfg["searches"] if x["id"] == r["sid"]), s.cfg["t_end"])
        q = next((x for x in s.cfg["searches"] if x["id"] == r["sid"]), {}); b_ = s.cfg["bases"].get(q.get("base"), {}).get("best", s.cfg["best"])["base"] + "b"
        res = score_folder(d, te, os.path.join(s.runs, r["name"] + "c", "v2.npz"), snap=os.path.join(s.runs, b_)) if d else None   # S36 sec 56: trip carry-over check
        res = settle(res, r["name"] + "c")
        if res and res.get("outcome") not in ("incomplete", None):           # S36 sec 70 rule 5: early_check with the other sizes; only OK runs count
            q_ = next((x for x in s.cfg["searches"] if x["id"] == r["sid"]), {})
            others = [os.path.basename(d) for d in glob.glob(os.path.join(s.runs, f"{s.cfg['prefix']}{r['sid']}_*c")) if os.path.basename(d) != r["name"] + "c"
                      and (glob.glob(os.path.join(d, "v2_*.out")) or os.path.exists(os.path.join(d, "v2.npz")))]   # sec 72: s.runs is the runs folder here
            ec = subprocess.run([sys.executable, os.path.join(PART2, "early_check.py"), r["name"] + "c", "--control", CONTROL.get(q_.get("base", "B"), "v68limB0K_0c"), "--by", str(q_.get("by", 79.5))]
                                + (["--sizes"] + others if others else []) + (["--allow"] + q_["allow"] if q_.get("allow") else []), capture_output=True, text=True, cwd=PART2)
            tail_ = " | ".join(l for l in (ec.stdout + ec.stderr).strip().splitlines() if l.strip())[-240:]
            if ec.returncode == 0: res["early"] = "OK"
            elif ec.returncode == 1: res["early"] = tail_; res["outcome"] = "invalid"
            else: res["early"] = "not checked: " + tail_
        if res:                                                  # S36 sec 68: control-oscillation warning (reported, never a relabel); controls reach 7.5-12.4 kV
            try:
                from osc_check import check as oscc
                a_, z_, r_, f_ = oscc(r["name"] + "c", res.get("sep")); res["osc"] = [round(a_, 1), z_, r_, round(f_ or 0, 1)]
                from osc_check import early as osce
                e_, ez_ = osce(r["name"] + "c", res.get("sep")); res["osc_early"] = [round(e_, 1), ez_]
                if e_ > OSC_EARLY: s.event(f"{r['sid']} size {r['size']:g}: WARNING early 5-45 Hz oscillation {e_:.1f} kV at {ez_} between r 76.5 and 79.2 (controls 4.7-6.3 kV)", True, key="osce" + r["name"])
                if a_ > OSC_WARN: s.event(f"{r['sid']} size {r['size']:g}: WARNING sustained {f_:.0f} Hz oscillation {a_:.1f} kV at {z_} from r {r_:.1f} (controls 7.5-12.4 kV)", True, key="osc" + r["name"])
            except Exception as e_: res["osc"] = f"osc_check error {e_!r:.80}"
        if res and res.get("outcome") not in ("incomplete", None):           # S36 sec 64: forced plants must carry no current after their forced time
            fc = subprocess.run([sys.executable, os.path.join(TOOLS, "forced_check.py"), "--case", os.path.join(s.root, r["name"]), "--rec", os.path.join(s.runs, r["name"] + "c")], capture_output=True, text=True)
            res["forced"] = (fc.stdout.strip().splitlines() or [""])[-1]
            if fc.returncode == 1: res["outcome"] = "invalid"; res["lost"] = res.get("lost", []) + ["forced plant still connected: " + res["forced"]]
        return res
    def clean(s, r, raw=True, keep=True):
        """Free the disk after one campaign run. keep: the record (every channel, 1 ms), run.log and the build files that the figure
        scripts read stay where they always are; without keep (before a retry) everything of the run goes."""
        n = r["name"]
        if not n.startswith(s.cfg["prefix"]) or not re.fullmatch(r"\w+", n): return
        rd, wd = os.path.join(s.runs, n + "c"), os.path.join(s.root, n)
        if not keep: shutil.rmtree(rd, ignore_errors=True); shutil.rmtree(wd, ignore_errors=True)
        else:
            if not os.path.exists(os.path.join(rd, "v2.npz")): return
            for top, _, fs in [x for d in ([rd] if raw else []) + [wd] for x in os.walk(d)]:
                for f in fs:
                    if f in ("v2.npz", "run.log", "v2.pscx", "v2.map", "replay_settings.txt") or f.endswith((".f", ".snp")): continue   # sec 62: snapshots kept (r 100 continuation)
                    try: os.remove(os.path.join(top, f))
                    except OSError: pass
        for f in glob.glob(os.path.join(s.qhome, f"*p2_{r['jid']}*.log*")):
            try: os.remove(f)
            except OSError: pass


PART2 = os.path.dirname(os.path.abspath(__file__))                # sec 72: the Machine (scoring) has no .home
CONTROL = {"A": "v68limA0K_0c", "B": "v68limB0K_0c", "D": "v68limD0K_0c"}   # S36 sec 70: frozen-control runs without a measure per base
OSC_WARN = 20.0                                                  # S36 sec 68: kV, about twice the 5-45 Hz amplitude of the no-measure controls
OSC_EARLY = 10.0                                                 # S36 sec 69: kV, r 76.5-79.2 without the plant stations (controls 4.7-6.3, P2sB 32, P6bB 4000 48)

def settle(res, rec):
    """S36 sec 63 (owner 2026-12-25: new outcome rule): a run without a separation is "prevented" only if settled_check.py says so, else "unsettled"."""
    if not res or res.get("outcome") not in ("prevented", "unsettled"): return res
    from settled_check import check
    _, v, why = check(rec); res["settled"] = why
    if v == "error": res["settled"] = "settled_check error: " + why; return res
    res["outcome"] = "prevented" if v == "prevented" else "unsettled"; return res


def score_folder(folder, t_end, record=None, snap=None):
    """Outcome and key numbers of one finished (or stopped) stage-C run; optionally writes its full record."""
    from legacy_out import load
    from pmu import pmu
    t, c = load(folder, "v2")
    if len(t) < 100: return None
    lost = []                                                    # S36 sec 56 (paper session): every named relay tripped at the end of the snapshot
    if snap and os.path.isdir(snap):                             # record must be tripped in the first samples of the stage-C record (base D lost Granada)
        ts, cs = load(snap, "v2")
        lost = [k for k in cs if k.startswith("T_R") and k in c and cs[k][-1] > 0.5 and np.asarray(c[k])[:20].min() < 0.5]
    r = t - 12.0; g = np.arange(r[0], r[-1], 0.005)
    F = np.median([c[k] / (2 * np.pi) for k in c if re.match(r"SyncUnit\(\d+\):Wspd$", k)], axis=0)
    bus = [k[2:-3] for k in c if re.match(r"V_\w+\[1\]$", k)]; V = {}
    for b in bus:
        try: p = pmu(t, *(c[f"V_{b}[{k}]"] for k in (1, 2, 3)), cycles=3); V[b] = np.interp(g, p["t"] - 12, p["V"])
        except Exception: pass
    first = lambda n: float(r[np.flatnonzero(c[n] > 0.5)[0]]) if n in c and (c[n] > 0.5).any() else None
    trips = {n[2:]: first(n) for n in c if re.match(r"T_[RA]\d", n)}; trips = {k: round(v, 3) for k, v in trips.items() if v is not None and v > 76.01}
    opened = {lab: round(first(n), 3) for n, lab in (("BRKM3", "pumps 49.8 Hz"), ("BRKM1", "pumps 49.5 Hz"), ("BRKMA", "Morocco tie")) if (first(n) or 0) > 76.01}
    sep_b, oos_ = first("BRKFR"), first("OOS"); sep = sep_b if sep_b is not None else (oos_ if oos_ is not None and oos_ > 76.01 else None)   # S36 sec 86 (paper): OOS = 1 counts as separated when the breaker has not opened by the end; the breaker time stays the separation time when it opened
    end = float(r[-1]); f = np.interp(g, r, F); last = g > end - 5; car = V.get("CAR")
    sl = lambda y: float(np.polyfit(g[last][:-20], y[last][:-20], 1)[0])
    out = {"r_end": round(end, 2), "f_min": round(float(f.min()), 3), "f_end": round(float(f[last].mean()), 3), "f_slope": round(sl(f), 4), "sep": sep and round(sep, 3), "oos": oos_ and round(oos_, 3),
           "n_trips": len(trips), "trips": trips, "opened": opened, "vcar_max": car is not None and round(float(car[20:-20].max()), 1), "vcar_end": car is not None and round(float(car[last][:-20].mean()), 1),
           "vcar_slope": car is not None and round(sl(car), 3)}
    if sep or f.min() < COLLAPSE_HZ: out["outcome"] = "collapsed"
    elif end < t_end - 12.0 - 0.3: out["outcome"] = "incomplete"
    else:
        calm = abs(out["f_end"] - 50) <= 0.5 and abs(out["f_slope"]) <= 0.02 and abs(out["vcar_slope"] or 0) <= 0.3 and not any(x > end - 8 for x in [*trips.values(), opened.get("Morocco tie", 0)])     # pump steps are a planned defence action: listed, not counted
        out["outcome"] = "prevented" if calm else "unsettled"
    if lost: out["outcome"] = "invalid"; out["lost"] = lost
    if record:                                                   # every channel at the recorded step, same format as export_records.py
        os.makedirs(os.path.dirname(record), exist_ok=True); names = list(c); D = np.array([c[k] for k in names], dtype=np.float32)
        np.savez_compressed(record, t=t, names=np.array(names), data=D)
        with np.load(record) as z: assert np.array_equal(z["data"], D, equal_nan=True) and len(z["t"]) == len(t)     # reads back before anything is deleted
    return out


class Campaign:
    def __init__(s, cfg, m, home=HERE, dry=False):
        s.cfg, s.m, s.home, s.dry = cfg, m, home, dry
        st = read(os.path.join(home, "state.json")); s.S = json.loads(st) if st else {"runs": {}, "parked": {}, "told": {}, "seq": 0, "hold": None}
    # ---- small helpers
    def event(s, m, wake=False, key=None):
        """key: said once until told[key] is cleared."""
        if key:
            if s.S["told"].get(key): return
            s.S["told"][key] = 1
        ln = time.strftime("%m-%d %H:%M ", time.localtime(s.m.now())) + ("WAKE " if wake else "info ") + m
        print(ln, flush=True)
        if not s.dry: open(os.path.join(s.home, "events.log"), "a", encoding="utf-8").write(ln + "\n")
    def runs(s, sid): return [r for r in s.S["runs"].values() if r["sid"] == sid]
    def active(s): return [r for r in s.S["runs"].values() if r["state"] == "active"]
    def result(s, sid):
        """size -> outcome of the finished runs of a search."""
        return {r["size"]: r["res"]["outcome"] for r in s.runs(sid) if r["state"] == "done" and r["res"]["outcome"] != "invalid"}   # sec 56
    def bracket(s, q):
        R = s.result(q["id"]); ok = sorted(k for k, v in R.items() if v == "prevented"); bad = sorted(k for k, v in R.items() if v != "prevented")
        hi = ok[0] if ok else None; lo = max([k for k in bad if hi is None or k < hi], default=None)
        return lo, hi, bool(ok and bad and bad[-1] > ok[0])
    def ready(s, q): return bool(q.get("ready")) and not q.get("retired") and q["id"] not in s.S["parked"] and not ("cmd" in q and "TO BE SET" in q["cmd"])
    def sizes(s, q):
        if "rel" not in q: return q["sizes"]
        p = next((x for x in s.cfg["searches"] if x["id"] == q["rel"]), None); hi = s.bracket(p)[1] if p and s.finished(p) else None
        if hi is None: return []
        return sorted({min(round(hi * f / 50) * 50 if hi > 100 else round(hi * f, 4), q["max"]) for f in q["factors"]})
    def limit_open(s, q):
        """Next sizes that narrow the limit: [first choice, then spares used only to fill a slot that would idle]."""
        if q.get("baseline") or q.get("single"): return []          # S36 sec 44: "single" = the listed sizes only, no bisection
        if any(v == "unsettled" for v in s.result(q["id"]).values()) and not q.get("unsettled_ok"): return []   # S36 sec 89 (paper): an unsettled size waits for its r 130 result before the next size is chosen
        lo, hi, _ = s.bracket(q); tol = q["tol"]
        if hi is None:
            R_ = s.result(q["id"]); fin = sorted(R_)                     # S36 sec 56 (_doc_unsettled): the two largest finished sizes unsettled without
            if len(fin) >= 2 and R_[fin[-1]] == "unsettled" and R_[fin[-2]] == "unsettled": return []   # a split: no larger size, a long run instead
            top = max(s.result(q["id"]), default=0)
            return [round(min(top * 1.5 if top > 2 else (top + q["max"]) / 2 if q["max"] - top > 2 * tol else q["max"], q["max"]), 6)] if top < q["max"] - 1e-9 else []
        if lo is None:                                           # even the smallest size prevents it: go down towards the no-measure value
            z = q.get("zero", 1.0775 if q.get("unit") == "pu" else 0.0); lo = z
        if hi - lo <= tol * 1.0001: return []
        return [round(lo + (hi - lo) * x, 6) for x in ((0.5, 0.25, 0.75) if hi - lo > 2 * tol else (0.5,))]
    def nolimit(s, q):
        """S36 sec 52: no size prevents: name the largest size actually finished (not q['max']) and whether it ended unsettled."""
        R = s.result(q["id"]); u = q.get("unit", "")
        if not R: return "no finished size"
        top = max(R); L = any(x.get("id") == q["id"] + "L" or x.get("long_of") == q["id"] for x in s.cfg["searches"])
        if R[top] == "unsettled": return f"unsettled at {top:g} {u} (no split by its end): " + ("long run queued" if L else "long run needed")
        return f"no size up to {top:g} {u} prevents the collapse"
    def settled(s, q, x):
        """True if other runs already give the answer for this size: above one that prevents, or below one that collapses."""
        lo, hi, odd = s.bracket(q); return not odd and ((hi is not None and x > hi) or (lo is not None and x < lo))
    def finished(s, q):
        S_ = s.sizes(q); R = s.result(q["id"]); bad = {r["size"] for r in s.runs(q["id"]) if r["state"] == "failed"}
        return bool(S_) and all(x in R or x in bad or s.settled(q, x) for x in S_) and not any(r["state"] == "active" for r in s.runs(q["id"])) and not [x for x in s.limit_open(q)[:1] if x not in bad]
    def candidates(s):
        """(search, size, attempt) in the order they should start; spares last."""
        main, spare = [], []
        for q in s.cfg["searches"]:
            if not s.ready(q): continue
            b0 = s.result(q["base"] + "0")
            if not q.get("baseline") and "prevented" in b0.values(): continue       # base does not collapse: no limit to find
            mine = {r["size"]: r for r in s.runs(q["id"])}; S_ = s.sizes(q)
            ok1 = q.get("baseline") or any(r["state"] == "done" and (r.get("res") or {}).get("early", "OK") == "OK" for r in mine.values())   # S36 sec 70 rule 3
            if not ok1 and any(r["state"] == "active" for r in mine.values()): continue          # one size first: wait until it passed early_check
            m0, sp0 = len(main), len(spare)
            for x in S_:
                if x in mine and mine[x]["state"] != "retry": continue
                if s.settled(q, x): continue                     # answered by another size
                main.append((q, x))
            for x, r in mine.items():
                if r["state"] == "retry" and x not in S_ and not s.settled(q, x): main.append((q, x))
            if S_ and not any(r["state"] in ("active", "retry") for r in mine.values()) and all(x in mine or s.settled(q, x) for x in S_):
                nx = [x for x in s.limit_open(q) if x not in mine]
                main += [(q, x) for x in nx[:1]]; spare += [(q, x) for x in nx[1:]]
            if not ok1: del main[m0 + 1:]; del spare[sp0:]                       # rule 3: a single size of an unchecked measure
        return main + spare, len(main)
    # ---- cycle
    def best(s, q):
        """Start case of a search: the best run, or the chain named in its base (bases.<X>.best)."""
        return {**s.cfg["best"], **s.cfg["bases"][q["base"]].get("best", {})}
    def spec_line(s, q, size, name):
        b = s.best(q); ln = next((l for l in read(os.path.join(TOOLS, b["spec"])).splitlines() if l.split("|")[0].strip() == b["line"]), None)
        if not ln: raise ValueError(f"{b['line']} not in {b['spec']}")
        P = dict(x.split("=", 1) for x in ln.split("|", 1)[1].split())
        for src in (s.cfg["overrides"], s.cfg["bases"][q["base"]]["keys"], q.get("keys", {})):
            for k, v in src.items():
                if v is None: P.pop(k, None); continue
                v = str(v).replace("{s}", f"{size:g}")
                if k.endswith("+"):                              # 'rvt+': replace single entries of a list key, keep the rest
                    k = k[:-1]; D = dict(x.split(":", 1) for x in P.get(k, "").split(",") if x); D.update(x.split(":", 1) for x in v.split(",")); v = ",".join(f"{a}:{c}" for a, c in D.items())
                P[k] = v
        return f"{name} | " + " ".join(f"{k}={v}" for k, v in P.items())
    def prebuild(s, q, size):
        """S36 sec 70 rules 1 / 2: refuse a build whose device would not start before the control's split, or whose proportional gain is too high."""
        pat = (q.get("keys") or {}).get("pat")
        if not pat or "cmd" in q or q.get("baseline"): return ""
        ctl = CONTROL.get(q["base"]); sep = next((r["res"].get("sep") for r in s.S["runs"].values() if r["name"] + "c" == ctl and r.get("res")), None)
        if not sep: return ""
        o = subprocess.run([sys.executable, os.path.join(s.home, "prebuild_check.py"), "--pat", pat.replace("{s}", f"{size:g}"), "--control", ctl, "--sep", str(sep)], capture_output=True, text=True, cwd=s.home)
        return (o.stdout.strip().splitlines() or [""])[-1] if o.returncode == 1 else ""
    def launch(s, q, size):
        why = s.prebuild(q, size)
        if why:
            s.S["parked"][q["id"]] = why; s.event(f"{q['id']} size {size:g} refused before the build: {why}", True, key="pre" + q["id"]); return
        key = f"{q['id']}@{size:g}"; old = s.S["runs"].get(key); n = old["tries"] + 1 if old else 1
        name = f"{s.cfg['prefix']}{q['id']}_" + f"{size:g}".replace(".", "p").replace("-", "m"); go = old.get("go", old["tries"]) + 1 if old else 1
        jid = f"{name}_{go}"                                                 # never reuse a job name: the queue ignores a name that has ended
        r = {"sid": q["id"], "size": size, "name": name, "jid": jid, "go": go, "tries": n, "state": "active", "t0": s.m.now()}
        if old: s.m.clean(r, keep=False)                                     # a retry starts from a fresh copy of the base case
        b, u = s.best(q), lambda p: p.replace("\\", "/")
        if "cmd" in q: cmd = q["cmd"].replace("{name}", name).replace("{s}", f"{size:g}")
        else:
            sp = os.path.join(s.home, "specs", name + ".txt"); os.makedirs(os.path.dirname(sp), exist_ok=True); write(sp, s.spec_line(q, size, name) + "\n")
            cmd = (f"python {u(TOOLS)}/make_stagec.py --base {b['base']} --pre-from {b['pre_from']} --cpus {{cpu}} --spec {u(sp)} --only {name} --dur-c {q.get('t_end', s.cfg['t_end']):g}")   # per-search t_end (long runs to r 130: 142)
        r["line"] = f"{jid} | 1 | - | cd {u(REPO)} && {cmd}"; s.S["runs"][key] = r; s.event(f"start {q['id']} size {size:g} {q.get('unit', '')} (try {n})")
        if "cmd" not in q and not q.get("baseline"):                        # S36 sec 70 rule 4: live early_check at r --by, stops a run that does nothing or oscillates
            try:
                lg = os.path.join(s.home, "logs", f"early_{name}.txt"); os.makedirs(os.path.dirname(lg), exist_ok=True)
                subprocess.Popen([sys.executable, os.path.join(s.home, "early_watch.py"), "--name", name, "--control", CONTROL[q["base"]], "--by", str(q.get("by", 79.5))] + (["--allow"] + q["allow"] if q.get("allow") else []),
                                 cwd=s.home, stdout=open(lg, "w"), stderr=subprocess.STDOUT, creationflags=0x00000008 | 0x00000200)
            except Exception as e_: s.event(f"early_watch not started for {name}: {e_!r}", True)
    def finish(s, r, rc):
        q = next((x for x in s.cfg["searches"] if x["id"] == r["sid"]), {}); r["t1"] = s.m.now()
        try: res = s.m.score(r) if (rc == 0 or r.get("stopped")) and not (r.get("cut") and rc != 0) else None
        except Exception as e: res = None; r["err"] = f"scoring: {type(e).__name__} {e}"
        if res and res["outcome"] != "incomplete":
            r.update(state="done", res=res); s.m.clean(r, raw=not q.get("keep_raw")); s.S["fails"] = 0
            s.event(f"{r['sid']} size {r['size']:g}: {res['outcome']} (f end {res['f_end']}, separation {res['sep']}, {res['n_trips']} trips, {(r['t1'] - r['t0']) / 3600:.1f} h)")
            if res["outcome"] == "invalid": s.event(f"{r['sid']} size {r['size']:g} INVALID: relays tripped in the snapshot are not tripped at the restart: {res.get('lost')}", True)
            if q.get("baseline") and res["outcome"] == "prevented": s.event(f"base {q['base']} does not collapse without a measure: its searches are paused, check the base", True)
            return
        if r.get("cut"): r["state"] = "skipped"; s.m.clean(r, keep=False); return
        txt = s.m.why(r); s.S["fails"] = s.S.get("fails", 0) + 1
        kind = "resource" if re.search(RESOURCE, txt) else "build" if re.search(PERMANENT, txt) else "licence" if re.search(LICENCE, txt, re.I) and re.search(r"RUN FAILED|not acquired|expired", txt) else "run"
        r["err"] = r.get("err") or kind; tail = next((l.strip() for l in reversed(txt.splitlines()) if re.search(r"RUN FAILED|refus|fail|Error", l, re.I)), "no message")[:200]
        if kind == "build":
            r["state"] = "failed"; s.S["parked"][r["sid"]] = tail; s.event(f"{r['sid']} parked: its case does not build or verify; the other measures go on. {tail}", True)
        elif kind in ("resource", "licence") or s.S["fails"] >= 4:          # not this run's fault: try again after a pause, no try used up
            r["state"] = "retry"; r["tries"] -= kind != "run"; s.S["pause"] = s.m.now() + 600
            s.event(f"starts paused 10 min ({kind}): {tail}", s.S["fails"] >= 4, key=f"pause{int(s.m.now() // 7200)}")
        elif r["tries"] < MAX_TRIES: r["state"] = "retry"; s.event(f"{r['sid']} size {r['size']:g} failed, tried again: {tail}")
        else:
            r["state"] = "failed"; s.event(f"{r['sid']} size {r['size']:g} failed {MAX_TRIES} times, left out: {tail}", True)
            if sum(x["state"] == "failed" for x in s.runs(r["sid"])) >= 2: s.S["parked"][r["sid"]] = tail
    def cap(s):
        """S36 sec 69: campaign slots = machine slots - solvers of other jobs (running, building with a slot file, or waiting in wait_solver.py);
        a number in part2_runs.json "slots" is an upper limit, "auto" = no limit."""
        try:
            sys.path.insert(0, TOOLS); import solver_slots as ss_
            pre = s.cfg["prefix"].lower(); sl = ss_._slots(clean=False); claimed = set(sl.values())
            other = sum(1 for d in ss_._solver_dirs() if d not in claimed and pre not in d.lower()) + sum(1 for d in sl.values() if pre not in d.lower())
            waiting = ps("(Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | ?{ $_.CommandLine -match 'wait_solver\\.py' }).Count").strip()
            sup_ = ps("Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | % { $_.CommandLine }")          # sec 72: a non-campaign run_v2 that waits for
            nsup = sum(1 for l in sup_.splitlines() if re.search(r"run_v2\.py\s+(\S+)", l) and not re.search(r"run_v2\.py\s+" + re.escape(s.cfg["prefix"]), l, re.I))   # a slot needs one too
            other = max(other, nsup)
            free = s.cfg["machine_slots"] - other - int(waiting or 0)
        except Exception: free = 4
        lim = s.cfg["slots"]; return max(0, free if lim == "auto" else min(free, int(lim)))
    def cycle(s):
        now = s.m.now(); cfg = s.cfg
        for r in s.active():
            rc = s.m.ended(r["jid"])
            if rc is not None: s.finish(r, rc); continue
            if now - r.get("seen", 0) >= 120:
                r["seen"] = now; L = s.m.live(r)
                if L:
                    if L[0] > r.get("r", 0) + 0.005: r["moved"] = now
                    r["r"], r["f"] = round(L[0], 2), round(L[1], 2); r["low"] = r.get("low", 0) + 1 if L[1] < STOP_HZ and L[0] >= 84.5 else 0
                    if r["low"] >= 2 and not r.get("stopped"): r["stopped"] = True; s.event(f"{r['sid']} size {r['size']:g} collapsed by r {L[0]:.1f}: stopped, slot free"); s.m.stop(r)
                q = next((x for x in cfg["searches"] if x["id"] == r["sid"]), {})
                if not r.get("moved") and now - r["t0"] > 5400 and "cmd" not in q:           # no output at all: never started, frees the slot
                    s.m.stop(r); r["state"] = "retry" if r["tries"] < MAX_TRIES else "failed"; s.event(f"{r['sid']} size {r['size']:g} gave no output for 90 min: slot freed, {r['state']}", True); continue
                if r.get("moved") and now - r["moved"] > 2400 and not r.get("stopped"):
                    r["moved"] = now; s.event(f"{r['sid']} size {r['size']:g} stands still at r {r.get('r')}: stopped, tried again"); s.m.stop(r)
        for q in cfg["searches"]:                                # S36 sec 44: a "single" search runs only its listed sizes; others are cut
            for r in s.runs(q["id"]):
                if r["state"] == "active" and not r.get("cut") and (q.get("retired") or (q.get("single") and r["size"] not in q["sizes"])):
                    r["cut"] = True; s.event(f"{r['sid']} size {r['size']:g} stopped at r {r.get('r', 76):.0f}: " + ("search retired" if q.get("retired") else "single-size search")); s.m.stop(r)
        for q in cfg["searches"]:                                # stop runs whose answer another run has given in the meantime
            for r in s.runs(q["id"]):
                if r["state"] == "active" and not r.get("stopped") and not r.get("cut") and not q.get("baseline") and r.get("r", 0) < 97 and s.settled(q, r["size"]):
                    r["cut"] = True; s.event(f"{r['sid']} size {r['size']:g} stopped at r {r.get('r', 76):.0f}: another size already answers it"); s.m.stop(r)
        if now - s.S.get("qcheck", 0) >= 120:                    # S36 sec 69 (owner): failures of the queued chain jobs (jobs_s36*.log) wake the agent
            s.S["qcheck"] = now; seen = set(s.S.get("qseen", []))
            for lf in glob.glob(os.path.join(s.m.qhome, "jobs_s36*.log")):
                try:
                    for ln in open(lf, encoding="utf-8", errors="ignore").read().splitlines()[-40:]:
                        if re.search(r"end\s+\S+\s+exit [1-9]|skip\s", ln) and (os.path.basename(lf) + ln) not in seen:
                            seen.add(os.path.basename(lf) + ln); s.event(f"queue job failed: {os.path.basename(lf)}: {ln.strip()}", True, key="q" + str(hash(lf + ln)))
                except OSError: pass
            s.S["qseen"] = sorted(seen)[-400:]
        if now - s.S.get("fwcheck", 0) >= 60:                    # S36 sec 69 (owner): close the firewall notices each new solver opens (= Cancel)
            s.S["fwcheck"] = now
            try:
                from close_fw_notices import close_notices
                k_ = close_notices(30)
                if k_: s.S["fw_closed"] = s.S.get("fw_closed", 0) + k_
            except Exception: pass
        if now - s.S.get("supcheck", 0) >= 300:                  # S36 sec 58: a run_v2.py supervisor that stopped logging while its solver writes on
            s.S["supcheck"] = now
            try:
                for ln in ps("Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | % { \"$($_.ProcessId)`t$($_.CommandLine)\" }").splitlines():
                    pid, _, cl = ln.partition("\t"); m_ = re.search(r"run_v2\.py\s+(\S+)\s+--work\s+(\S+)", cl)
                    if not m_: continue
                    rl, o1 = os.path.join(s.m.runs, m_.group(1), "run.log"), os.path.join(m_.group(2), "v2.gf81_x86", "v2_01.out")
                    if os.path.exists(rl) and os.path.exists(o1) and now - os.path.getmtime(rl) > 300 and now - os.path.getmtime(o1) < 120:
                        s.event(f"supervisor of {m_.group(1)} (PID {pid}) silent for {(now - os.path.getmtime(rl)) / 60:.0f} min while its solver writes: recover_stage.py at its end", True, key="sup" + m_.group(1))
            except Exception as e_: s.event(f"supervisor check failed: {e_!r}", key="supchk")
        if now - s.S.get("dcheck", 0) >= 300:
            s.S["dcheck"] = now; gone = s.m.daemons(); s.S["gone"] = s.S.get("gone", 0) + 1 if gone else 0
            if s.S["gone"] == 2: s.m.start_daemons(); s.event(f"restarted: {', '.join(gone)}", True)
            elif s.S["gone"] > 2 and s.S["gone"] % 12 == 0: s.event(f"still missing: {', '.join(gone)}", True)
            s.S["rec_gb"] = round(s.m.records_gb(), 2)
            if s.S["rec_gb"] > cfg["records_cap_gb"]: s.event(f"kept records reach {s.S['rec_gb']} GB (soft budget {cfg['records_cap_gb']} GB; the disk floor is what stops new starts)", key="cap")
        cand, n_main = s.candidates(); hold = None; started = 0
        cap = s.cap()                                            # S36 sec 69 (owner): fill every slot the other jobs do not need
        while cand and len(s.active()) < cap:
            F, n = s.m.free(), len(s.active())
            fresh = sum(1 for r in s.active() if now - r["t0"] < 300); left = F["disk"] - cfg["disk_per_run_gb"] * n
            if now < s.S.get("pause", 0): hold = "pause after failures"
            elif left - cfg["disk_per_run_gb"] < cfg["disk_floor_gb"]: hold = f"disk {F['disk']:.1f} GB free"
            elif F["commit"] - 1.5 * fresh < cfg["commit_floor_gb"] or F["ram"] < cfg["ram_floor_gb"]: hold = f"memory: {F['ram']:.1f} GB RAM, {F['commit']:.1f} GB commit free"
            elif s.m.solvers() + sum(1 for r in s.active() if now - r["t0"] < 120) >= cfg["machine_slots"]: hold = "all solver slots of the machine are taken"
            if hold: break
            q, x = cand.pop(0); started += 1
            try: s.launch(q, x)
            except Exception as e: s.S["parked"][q["id"]] = str(e); s.event(f"{q['id']} parked: {type(e).__name__} {e}", True); cand = [c for c in cand if c[0]["id"] != q["id"]]
        if hold:
            s.S["hold"] = s.S["hold"] if s.S.get("hold") else now
            if now - s.S["hold"] > HOLD_WAKE_S: s.event(f"slots idle for 30 min: {hold}", True, key="hold")
        else: s.S["hold"] = None; s.S["told"].pop("hold", None)
        free_ = cap - len(s.active())                                # S36 sec 80 (owner 2026-12-26 "one slot is free"): a slot free with NOTHING ready
        if free_ > 0 and not cand:                                   # never set "hold" above, so it never woke; wake after 15 min
            s.S["idle"] = s.S.get("idle") or now
            if now - s.S["idle"] > 900: s.event(f"{free_} slot(s) free for 15 min and nothing ready: release the next job (unforced v78, continuations, refinements)", True, key="idle")
        else: s.S["idle"] = None; s.S["told"].pop("idle", None)
        for q in cfg["searches"]:
            if not q.get("baseline") and q["id"] not in s.S["parked"] and s.ready(q) and s.finished(q):
                lo, hi, odd = s.bracket(q)
                s.event(f"{q['id']} limit: " + (s.nolimit(q) if hi is None else f"{hi:g} {q.get('unit', '')} prevents, {'nothing smaller tested fails' if lo is None else f'{lo:g} does not'}")
                        + (" (NOT MONOTONE: a larger size failed)" if odd else ""), odd, key="lim" + q["id"])
        todo = max(0, n_main - started) + len(s.active()); nxt = [q["id"] for q in cfg["searches"] if not q.get("ready")]
        if todo < cap + 3 and nxt: s.event(f"only {todo} runs left before slots idle; build next: {', '.join(nxt[:3])}", False, key="low" + ",".join(nxt))
        if not s.active() and not cand and not nxt: s.event("campaign finished", True, key="end")
        if not s.dry: s.save(hold, len(cand))
    def save(s, hold, waiting):
        s.m.submit(s.active()); write(os.path.join(s.home, "state.json"), json.dumps(s.S, indent=1))
        o = [f"# Part II campaign, {time.strftime('%Y-%m-%d %H:%M', time.localtime(s.m.now()))}", "",
             f"{len(s.active())}/{s.cfg['slots']} slots busy, {waiting} more ready, records {s.S.get('rec_gb', 0)} GB" + (f", HOLD: {hold}" if hold else ""), "", "| search | what | done | running | limit | note |", "|---|---|---|---|---|---|"]
        for q in s.cfg["searches"]:
            lo, hi, odd = s.bracket(q); R = s.result(q["id"]); a = [f"{r['size']:g}" + (f" (r {r['r']:.0f})" if r.get("r") else "") for r in s.runs(q["id"]) if r["state"] == "active"]
            lim = "INVALID (see note)" if q.get("invalid") else "" if q.get("baseline") else f"{'?' if lo is None else format(lo, 'g')} to {format(hi, 'g')} {q.get('unit', '')}" if hi is not None else (f"> {lo:g}" if lo is not None else "")
            note = "PARKED: " + s.S["parked"][q["id"]][:80] if q["id"] in s.S["parked"] else "" if q.get("ready") else "to be built"
            o.append(f"| {q['id']} | {q['what']} | " + " ".join(f"{k:g}:{v[:4]}" for k, v in sorted(R.items())) + f" | {' '.join(a)} | {lim}{' (not monotone)' if odd else ''} | {note} |")
        write(os.path.join(s.home, "STATUS.md"), "\n".join(o) + "\n")
        INV = {q["id"] for q in s.cfg["searches"] if q.get("invalid")}            # S36 sec 55: searches whose results are invalid (base D Granada reconnect)
        rows = [r for r in s.S["runs"].values() if r["state"] == "done"]; H = ["outcome", "sep", "n_trips", "f_min", "f_end", "f_slope", "vcar_max", "vcar_end", "vcar_slope", "r_end"]
        write(os.path.join(s.home, "results.csv"), "search,size,run," + ",".join(H) + ",first_trips\n" + "".join(
            f"{r['sid']},{r['size']:g},{r['name']}c," + ",".join(("INVALID:" if h == "outcome" and r["sid"] in INV else "") + ("" if r["res"][h] is None else str(r["res"][h])) for h in H) + ',"' + " ".join(f"{k}@{v:.2f}" for k, v in sorted(r["res"]["trips"].items(), key=lambda kv: kv[1])[:6]) + '"\n' for r in rows))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--once", action="store_true"); ap.add_argument("--dry", action="store_true"); ap.add_argument("--status", action="store_true"); ap.add_argument("--rescore", action="store_true", help="score finished runs again from their kept records (stop the driver first)"); A = ap.parse_args()
    if A.status: print(read(os.path.join(HERE, "STATUS.md"))); sys.exit()
    CF = os.path.join(HERE, "part2_runs.json"); cfg = json.load(open(CF, encoding="utf-8")); C = Campaign(cfg, Machine(cfg), dry=A.dry)
    if A.rescore:
        for k, r in C.S["runs"].items():
            f = os.path.join(C.m.runs, r["name"] + "c")
            if r["state"] == "done" and os.path.exists(os.path.join(f, "v2.npz")):
                new = score_folder(f, cfg["t_end"])
                if new and new["outcome"] != r["res"]["outcome"]: C.event(f"{k} scored again: {r['res']['outcome']} -> {new['outcome']} ({new['opened']})")
                r["res"] = new or r["res"]
        C.save(None, []); sys.exit()
    if A.dry: C.launch = lambda q, x: (C.S["runs"].__setitem__(f"{q['id']}@{x:g}", {"sid": q["id"], "size": x, "state": "active", "t0": 0, "jid": "dry", "name": "dry"}), print("would start", q["id"], x, "\n ", C.spec_line(q, x, "NAME")[:3000] if "cmd" not in q else q["cmd"]))
    while True:
        try: C.cfg = C.m.cfg = json.load(open(CF, encoding="utf-8")); C.S["told"].pop("cfg", None)
        except ValueError as e: C.event(f"part2_runs.json cannot be read, last good version kept: {e}", True, key="cfg")
        C.cycle()
        if A.once or A.dry: break
        time.sleep(20)
