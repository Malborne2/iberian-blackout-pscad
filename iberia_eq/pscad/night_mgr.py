r"""Overnight manager of Part II (paper session's overnight rules, 2026-12-30). Every 5 min:
 - scores each finished stage C run (collapsed: median frequency below 47.5 Hz; prevented: settled_check says prevented, no
   separation, frequency above 49.0 Hz at the end; else not settled) and compresses its outputs (NTFS LZX, lossless);
 - queues the next rung of the short cases P2s, P5c, P6a (stage C only) when no round 1 job can use a slot for 20 min and 18 GB is free;
 - exits (= wakes the session) when a follow-up needs a hand (round 2, P2r, P5, own-chain sizes), when the disk is below 15 GB,
   when no solver ran for 30 min, or at 07:00.
usage: python iberia_eq/pscad/night_mgr.py
"""
import glob, json, os, re, shutil, subprocess, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); W = "C:/PSCAD_work/claude-main"
from legacy_out import load
from queue_waiting import waiting, B
OUT = os.path.join(HERE, "mitigation", "part2v2", "night_outcomes.json"); RUNS = W + "/v2_runs"
LONG = ("gfm", "gfm34", "p1", "p3f", "p4", "p4e", "p7", "p10s800")
# short cases: size of round 1, smaller rungs, larger rungs (nearest first); "stronger" = larger number except where noted
LADDER = {"P2s1": (1500, [1250, 1000, 750], [2000, 2500]), "P6a": (1200, [900, 600], []), "P5c": (5, [3], [8, 12])}

def record(job):
    c = job[4:] if job.startswith("C112") else ""
    if job == "CREF": return "v112p2REFc"
    if job == "C112ge2C": return "v112ge2Cc"
    if not c: return None
    return f"v112{c}Cc" if c in LONG or c in ("p2r", "p5") else f"v112p2{c.replace('@', '_')}c"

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
               separation=round(float(r[np.argmax(sep)]), 2) if sep.any() else None, trips=trips[:6], n_trips=len(trips))
    if res["fmin"] < 47.5: res["outcome"] = "collapsed"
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

def main():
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
            if res["follow"] and res["follow"].startswith("hand"): wake.append(f"{job} {res['outcome']}: follow-up by hand ({res['follow']})")
            if job == "CREF" and res["outcome"] != "collapsed": wake.append("CREF does not collapse")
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
        time.sleep(300)

def follow(code, res):
    """round 2 / 3 by the rules: 'auto <code>@<size>', 'hand: ...' or None."""
    if res["outcome"] not in ("prevented", "collapsed"): return None
    base, _, size = code.partition("@"); prev = res["outcome"] == "prevented"
    if base in LADDER:
        first, small, large = LADDER[base]
        side = small if prev else large
        if size:                                           # a rung: go on only while the outcome is the same as round 1's side
            seq = small if float(size) < first else large
            if (float(size) < first) != prev: return None
            side = seq[seq.index(int(float(size))) + 1:]
        return f"auto {base}@{side[0]}" if side else None
    if base == "P2s3" and not prev: return "hand: delay 2 s of P2s, if the 1 s run prevented"
    if base in ("p2r", "p5"): return "hand: " + ("next smaller" if prev else "next larger") + " size of " + base
    if base in LONG and prev and base in ("gfm", "p1", "p4", "p4e", "p10s800", "gfm34"):
        forced = [k for t, k in res["trips"] if abs(t - 57.22) > .5 and abs(t - 76.44) > .5]
        return "hand: round 2 (forced first trips) or next smaller rung of " + base + f"; trips seen {len(forced)}"
    if base in ("gfm", "p1", "p4", "p4e", "p10s800", "p7"): return "hand: " + ("next smaller" if prev else "next larger") + " rung of " + base
    return None

def queue(code):
    name = "v112p2" + code.replace("@", "_")
    base = code.split("@")[0]
    md = os.path.join(HERE, "mitigation", "predictions", name + ".md")
    if not os.path.exists(md):
        open(md, "w", encoding="utf-8", newline="\n").write(f"chain: {name}\ncommand: none (round 3 of the overnight rules 2026-12-30: next rung of {base})\n"
            f"outcome: unsettled\nreason: rung chosen by the outcome of the run before it; no own offline run\n\nWritten by claude-main before the PSCAD run.\n")
    stem = "jobs_s36n8" + time.strftime("%H%M")
    job = "C112" + code
    f = os.path.join(HERE, f"queue_{stem}.txt")
    open(f, "w", encoding="utf-8", newline="\n").write(f"# night follow-up (round 3, claude-main)\n{job} | 1 | ok:jobs_s36n71:CHKREF | cd {W.replace('C:', '/c')}/w36 && python iberia_eq/pscad/v112_run.py c {code} {{cpu}}  # night follow-up\n")
    p = subprocess.run([sys.executable, os.path.join(HERE, "queue_check.py"), "--add", f, "--name", stem], cwd=HERE, capture_output=True, text=True)
    print(time.strftime("%H:%M"), "queued", job, p.stdout.strip()[-200:], flush=True)

if __name__ == "__main__":
    main()
