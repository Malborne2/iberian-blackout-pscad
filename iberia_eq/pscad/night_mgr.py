r"""Overnight manager of Part II (paper session's overnight rules, 2026-12-30). Every 5 min:
 - scores each finished stage C run (collapsed: median frequency below 47.5 Hz; prevented: settled_check says prevented, no
   separation, frequency above 49.0 Hz at the end; else not settled) and compresses its outputs (NTFS LZX, lossless);
 - queues the next rung of the short cases P2s, P5c, P6a (stage C only) when no round 1 job can use a slot for 20 min and 18 GB is free;
 - exits (= wakes the session) when a follow-up needs a hand (round 2, P2r, P5, own-chain sizes), when the disk is below 15 GB,
   when no solver ran for 30 min, or at 07:00.
usage: python iberia_eq/pscad/night_mgr.py
"""
import ast, glob, json, os, re, shutil, subprocess, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); W = "C:/PSCAD_work/claude-main"
from legacy_out import load
from queue_waiting import waiting, B
OUT = os.path.join(HERE, "mitigation", "part2v2", "night_outcomes.json"); RUNS = W + "/v2_runs"
LONG = ("gfm", "gfm34", "p1", "p3f", "p4", "p4e", "p7", "p10s800")
# short cases: size of round 1, smaller rungs, larger rungs (nearest first); "stronger" = larger number except where noted
LADDER = {"p2r": (150, [100, 50], [250, 350]), "p5": (1125, [1115, 1105], [1150]),   # p5 in mV/V: 1125 = 1.125 pu
          "P2s1": (1500, [1250, 1000, 750], [2000, 2500]), "P6a": (1200, [900, 600], []), "P5c": (5, [3], [8, 12])}

def record(job):
    c = job[4:] if job.startswith("C112") else ""
    if job == "CREF": return "v112p2REFc"
    if job == "C112ge2C": return "v112ge2Cc"
    if not c: return None
    b = c.partition("@")[0]; b = b[:-1] if b.endswith("F") else b
    return f"v112{c.replace('@', '_')}Cc" if b in LONG or b in ("p2r", "p5") else f"v112p2{c.replace('@', '_')}c"

def finished():
    out = {}
    for f in glob.glob(B + "/jobs_s36n*.log"):
        for l in open(f, encoding="utf-8", errors="replace"):
            m = re.match(r"\S+ end +(C112\S+|CREF) exit 0\b", l)
            if m and m[1] != "C112geC": out[m[1]] = os.path.basename(f)          # geC: superseded, no record
    return out

def score(rec):
    t, c = load(f"{RUNS}/{rec}", "v2"); r = np.asarray(t) - 12.0; n = len(r)
    F = np.median([np.asarray(c[k], float)[:n] for k in c if k.endswith(":Wspd")], axis=0) / (2 * np.pi)   # Wspd in rad/s
    trips = sorted((round(float(r[np.argmax(np.asarray(c[k])[:n] > .5)]), 2), k) for k in c if k.startswith("T_R") and (np.asarray(c[k])[:n] > .5).any())
    sep = np.asarray(c["BRKFR"])[:n] > .5 if "BRKFR" in c else np.zeros(n, bool)
    res = dict(end=round(float(r[-1]), 1), fmin=round(float(F[r > 1].min()), 2), fend=round(float(F[-1]), 3),
               separation=round(float(r[np.argmax(sep)]), 2) if sep.any() else None, trips=trips[:6], n_trips=len(trips),
               first_two=sorted(k for x, k in trips if k in ("T_R1_Granada", "T_R2_Badajoz4a")))
    if res["fmin"] < 47.5: res["outcome"] = "collapsed" if F[-1] < 47.5 else "not settled"   # a dip that recovers is not a collapse
    else:
        p = subprocess.run([sys.executable, os.path.join(HERE, "mitigation", "part2", "settled_check.py"), rec], capture_output=True, text=True, cwd=HERE,
                           env=dict(os.environ, PSCAD_RUNS=RUNS, PSCAD_CASES=W))
        res["settled_check"] = p.stdout.strip()[-300:]
        ok = p.returncode == 0 and not sep.any() and res["fend"] > 49.0 and res["end"] > 129
        res["outcome"] = "prevented" if ok else "not settled"
    return res

def solvers(): return subprocess.run(["tasklist", "/FI", "IMAGENAME eq v2.exe", "/NH"], capture_output=True, text=True).stdout.count("v2.exe")
def ready_round1():
    """a waiting round 1 job whose dependencies are all done: it, not a follow-up, takes a free slot."""
    ev, lines = {}, []
    for f in glob.glob(B + "/*.log"):
        for l in open(f, encoding="utf-8", errors="replace"):
            m = re.match(r"\S+ end +(\S+) exit 0\b", l)
            if m: ev[os.path.splitext(os.path.basename(f))[0], m[1]] = 1
    W_ = set(waiting())
    for f in glob.glob(B + "/queue.d/*.txt"):
        stem = os.path.splitext(os.path.basename(f))[0]
        for l in open(f, encoding="utf-8", errors="replace"):
            p = [x.strip() for x in l.split("|", 3)]
            if len(p) == 4 and p[0] in W_ and "night follow-up" not in l:
                deps = [d.split(":") for d in p[2].split(",") if d.strip() not in ("", "-")]
                if all(((d[1], d[2]) if len(d) == 3 else (stem, d[-1])) in ev for d in deps): return p[0]
    return None

def compress(rec):
    subprocess.run(["compact", "/c", "/exe:lzx", os.path.join(os.path.normpath(RUNS), rec, "*.out"), "/i", "/q"], capture_output=True)

def compress_finished(seen):
    """paper 2026-12-30: every finished record of the night (run.log says the outputs are copied), once."""
    for d in glob.glob(os.path.join(os.path.normpath(RUNS), "*")):
        log = os.path.join(d, "run.log")
        if d in seen or not os.path.exists(log) or time.time() - os.path.getmtime(log) > 86400: continue
        if "outputs copied" in open(log, encoding="utf-8", errors="replace").read()[-2000:] or "outputs of the failed run copied" in open(log, encoding="utf-8", errors="replace").read()[-2000:]:
            compress(os.path.basename(d)); seen.add(d)

def low_priority():                                        # not on the fast cores (logical 0-7); compact inherits both
    import ctypes
    k = ctypes.windll.kernel32; h = k.GetCurrentProcess()
    k.SetPriorityClass(h, 0x4000); k.SetProcessAffinityMask(ctypes.c_void_p(h), ctypes.c_size_t(sum(1 << i for i in range(8, os.cpu_count()))))

def main():
    low_priority(); seen = set()
    done = json.load(open(OUT)) if os.path.exists(OUT) else {}
    idle_since = free_since = None
    while True:
        wake = []
        for job in finished():
            if job in done: continue
            rec = record(job)
            try: res = score(rec)
            except Exception as x: res = dict(outcome="error", why=repr(x)[:200])
            res["record"] = rec; res["follow"] = follow(job[4:], res) if job.startswith("C112") and job != "C112ge2C" else None
            done[job] = res; print(time.strftime("%H:%M"), job, json.dumps(res), flush=True)
            json.dump(done, open(OUT, "w"), indent=1); compress(rec)
            if res["outcome"] == "error": wake.append(f"{job}: not scored: {res['why']}")
            if res["follow"] and res["follow"].startswith("own chain"): wake.append(f"{job} {res['outcome']}: {res['follow']} (build it, at most one per case)")
            if job == "CREF" and res["outcome"] != "collapsed": wake.append("CREF does not collapse")
        compress_finished(seen)
        try: wake += failures()
        except Exception as x: wake.append(f"failure reader: {x!r}")
        gb = shutil.disk_usage("C:/PSCAD_work").free / 1e9
        n = solvers(); now = time.time()
        idle_since = (idle_since or now) if n == 0 else None
        free_since = (free_since or now) if n < 8 and not ready_round1() else None
        if gb < 15: wake.append(f"disk {gb:.1f} GB free (below 15)")
        if idle_since and now - idle_since > 1800: wake.append("no solver ran for 30 min")
        if time.strftime("%H") == "07": wake.append("07:00: send the morning message")
        if free_since and now - free_since > 1200 and gb >= 18:
            due = [(j, d) for j, d in done.items() if str(d.get("follow", "")).startswith("auto ") and not d.get("queued")]
            if due:
                j, d = due[0]; queue(d["follow"][5:]); d["queued"] = True; free_since = None; json.dump(done, open(OUT, "w"), indent=1)
        if wake: print("WAKE:", "; ".join(wake), flush=True); return
        for _ in range(15):                               # CSPEC: every stage C waits on it, so a failure is told at once
            time.sleep(20)
            f = B + "/jobs_s36n73.log"; s = open(f, encoding="utf-8", errors="replace").read() if os.path.exists(f) else ""
            if re.search(r" end +CSPEC exit (?!0\b)\S+", s): print("WAKE: CSPEC failed: all stage C jobs wait on it, see q_jobs_s36n73_CSPEC.log", flush=True); return

FAILS = os.path.join(HERE, "mitigation", "part2v2", "night_failures.json")
TECH = (r"licen[cs]e|seat refused|refused solver|ConnectionRefused|10061|stage 'launch'|no free solver slot|solver did not start|"
        r"no output file written|no new samples for|port ")        # paper 2026-12-30: technical causes, requeued once
def queue_state():
    """{(stem, id): (line, deps)} of the job files in the queue, and {(stem, id): last event} from their logs."""
    jobs, ev = {}, {}
    for f in glob.glob(B + "/queue.d/*.txt"):
        stem = os.path.splitext(os.path.basename(f))[0]
        for l in open(f, encoding="utf-8", errors="replace"):
            p = [x.strip() for x in l.split("|", 3)]
            if len(p) == 4 and not p[0].startswith("#"):
                jobs[stem, p[0]] = (l.rstrip("\n"), [tuple(q.split(":")[1:]) if len(q.split(":")) == 3 else (stem, q.split(":")[-1]) for q in p[2].split(",") if q.startswith(("ok:", "job:"))])
        lg = B + f"/{stem}.log"
        if os.path.exists(lg):
            for l in open(lg, encoding="utf-8", errors="replace"):
                m = re.match(r"\S+ (start|end|skip|retry) +([^\s:]+)(?: exit (\S+))?", l)
                if m: ev[stem, m[2]] = m[1] + (" " + m[3] if m[3] else "")
    return jobs, ev

def signature(stem, job):
    txt = ""
    f = B + f"/q_{stem}_{job}.log"
    if os.path.exists(f): txt = open(f, encoding="utf-8", errors="replace").read()[-6000:]
    b = re.search(r"see (build_\S+\.log)", txt)
    for x in ([os.path.join(HERE, b[1].rstrip(":"))] if b else []) + ([os.path.join(os.path.normpath(RUNS), "v112" + job[4:] + ("b" if job[0] == "G" else "Cc"), "run.log")] if job[:4] in ("G112", "C112") else []):
        if os.path.exists(x) and time.time() - os.path.getmtime(x) < 43200: txt += open(x, encoding="utf-8", errors="replace").read()[-6000:]
    bad = [l for l in txt.splitlines() if re.search(r"RUN FAILED|REFUSED|Error|STOP|FAIL ", l)]
    return re.sub(r"[\d.:]+", "#", bad[-1])[-160:] if bad else "no message", bool(re.search(TECH, txt, re.I))

def failures():
    """requeue a technically failed job and what was skipped behind it, once; return what needs a look."""
    jobs, ev = queue_state()
    failed = [k for k, e in ev.items() if k in jobs and e.startswith("end ") and e != "end 0"]
    if not os.path.exists(FAILS): json.dump({"seen": [list(k) for k in failed], "requeued": {}}, open(FAILS, "w")); return []
    S = json.load(open(FAILS)); wake = []
    for k in failed:
        if list(k) in S["seen"]: continue
        S["seen"].append(list(k)); sig, tech = signature(*k); job = k[1]
        if job == "CHKREF": wake.append("CHKREF failed: CREF does not collapse, or its record cannot be read"); continue
        if not tech or job in S["requeued"]:
            wake.append(f"{k[0]} {job} failed ({'second time, ' if job in S['requeued'] else ''}{sig})"); continue
        S["requeued"][job] = sig
        group = [k]
        while True:                                        # everything behind it that was skipped or still waits on it
            more = [j for j, (_, deps) in jobs.items() if j not in group and ev.get(j, "skip").startswith("skip") and any(d in group for d in deps)
                    and all(d in jobs or ev.get(d) == "end 0" for d in deps)]   # not an old copy that waits on a withdrawn file
            if not more: break
            group += more
        stem = "jobs_s36n9" + time.strftime("%H%M%S")
        names = {j[1] for j in group}; lines = [f"# night requeue of {job} (claude-main): {sig}"]
        for j in group:
            p = jobs[j][0].split("|", 3); deps = []
            for d in p[2].strip().split(","):
                q = d.strip().split(":")
                if len(q) < 2: deps.append(d.strip()); continue
                src = (q[1], q[2]) if len(q) == 3 else (j[0], q[1])
                deps.append(f"ok:{stem if src in group else src[0]}:{src[1]}")
            p[2] = f" {','.join(deps) or '-'} "; lines.append("|".join(p))
        f = os.path.join(HERE, f"queue_{stem}.txt"); open(f, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
        r = subprocess.run([sys.executable, os.path.join(HERE, "queue_check.py"), "--add", f, "--name", stem], cwd=HERE, capture_output=True, text=True)
        if any(j[0] != stem and "night follow-up" not in jobs[j][0] for j in group): open(B + "/queue.d/PRIORITY.lst", "a").write(stem + "\n")
        print(time.strftime("%H:%M"), "requeued", sorted(names), "as", stem, "-", sig, r.stdout.strip()[-100:], flush=True)
    json.dump(S, open(FAILS, "w"), indent=1)
    return wake

def follow(code, res):
    """round 2 / 3 by the rules: 'auto <code>' (queued here), 'own chain: ...' (needs a new chain from r 0) or None."""
    if res["outcome"] not in ("prevented", "collapsed") or code in ("REF", "p3f"): return None
    base, _, size = code.partition("@"); prev = res["outcome"] == "prevented"
    if base.endswith("F"): return f"own chain: next smaller rung of {base[:-1]}" if prev and base[:-1] != "gfm34" else None
    if base in ("gfm", "p1", "p4", "p4e", "p10s800", "gfm34") and prev and len(res.get("first_two", [])) < 2: return f"auto {base}F"
    if base in LADDER:
        first, small, large = LADDER[base]
        side = small if prev else large
        if size:                                           # a rung: go on only while the outcome is the same as round 1's side
            if (float(size) < first) != prev: return None
            seq = small if float(size) < first else large
            side = seq[seq.index(int(float(size))) + 1:]
        return f"auto {base}@{side[0]}" if side else None
    if base == "P2s3" and not prev: return "own chain: delay 2 s of P2s, if the 1 s run prevented"
    if base in ("gfm", "p1", "p4", "p4e", "p10s800", "p7"): return f"own chain: next {'smaller' if prev else 'larger'} rung of {base}"
    return None

GUARD = W + "/repo/iberia_eq/pscad/mitigation/MITIGATION_RUNS.txt"   # the list the running guard reads
def guard_has(tag):
    """add the G tag to the guard's log-only list (and the w36 copy) and confirm with the guard's own mit_tags()."""
    fn = next(x for x in ast.parse(open(os.path.join(HERE, "run_guard.py"), encoding="utf-8").read()).body if getattr(x, "name", "") == "mit_tags")
    ns = {"MITF": GUARD}; exec(compile(ast.Module([fn], []), "run_guard.py", "exec"), ns)
    for f in (GUARD, os.path.join(HERE, "mitigation", "MITIGATION_RUNS.txt")):
        s = open(f, encoding="utf-8").read()
        if not any(l.split()[:1] == [tag] for l in s.splitlines()):
            open(f, "a", encoding="utf-8").write(("" if s.endswith("\n") else "\n") + f"{tag}  # Part II follow-up (night_mgr): never stopped for differing from the best run\n")
    return tag in ns["mit_tags"]()

def queue(code):
    """queue a follow-up outside PRIORITY.lst; forced and p2r / p5 runs get a G job (dry run first) and a C job behind it."""
    base = code.partition("@")[0]; two = base.endswith("F") or base in ("p2r", "p5")
    cd = f"cd {W.replace('C:', '/c')}/w36 && python iberia_eq/pscad/v112_run.py"
    jobs = [f"# night follow-up (claude-main): {code}"]
    have = next((k for k in queue_state()[0] if k[1] == "G112" + code), None)
    gdep = f"ok:{have[0]}:{have[1]}," if have else ""
    if two and not have:
        subprocess.run([sys.executable, os.path.join(HERE, "v112_run.py"), "g", code, "12"], capture_output=True, text=True, env=dict(os.environ, STAGE_CHECK_ONLY="1"))
        name = f"v112{code.replace('@', '_')}ge"; log = os.path.join(HERE, f"build_{name}.log")
        if not os.path.exists(log) or "checks passed" not in open(log, encoding="utf-8", errors="replace").read()[-600:]:
            print(time.strftime("%H:%M"), "SKIPPED", code, "- its G dry run did not pass, see", log, flush=True); return
        if not guard_has(name + "b"): print(time.strftime("%H:%M"), "REFUSED", code, "- tag", name + "b", "not in the guard list", flush=True); return
        gdep = f"ok:G112{code},"
        jobs.append(f"G112{code} | 1 | - | {cd} g {code} {{cpu}} && true \"night follow-up\"")
    jobs.append(f"C112{code} | 1 | {gdep}ok:jobs_s36n73:CSPEC | {cd} c {code} {{cpu}} && true \"night follow-up\"")
    stem = "jobs_s36n8" + time.strftime("%H%M%S")
    f = os.path.join(HERE, f"queue_{stem}.txt")
    open(f, "w", encoding="utf-8", newline="\n").write("\n".join(jobs) + "\n")
    p = subprocess.run([sys.executable, os.path.join(HERE, "queue_check.py"), "--add", f, "--name", stem], cwd=HERE, capture_output=True, text=True)
    print(time.strftime("%H:%M"), "queued", code, p.stdout.strip()[-200:], p.stderr.strip()[-300:], flush=True)

if __name__ == "__main__":
    main()
