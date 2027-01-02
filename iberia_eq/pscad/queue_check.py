r"""S36 sec 155 (paper session): check queue job files the way queue_runner reads them, so an unreadable line is reported, not skipped silently.
The runner drops a whole file if one line cannot be read; this also reports dependencies that no file contains.
usage: python iberia_eq\pscad\queue_check.py [--dir <queue.d>]            check the live folder (exit 1 on any problem)
       python iberia_eq\pscad\queue_check.py --add <file> --name <stem>   check <file> and only then copy it into the folder as <stem>.txt
"""
import argparse, glob, os, re, shutil, subprocess, sys
BASH = "C:/Program Files/Git/bin/bash.exe"                       # as queue_runner
QUEUE = r"C:\PSCAD_work\claude-main\repo\iberia_eq\pscad\queue.d"


def read(path):
    jobs, bad = [], []
    try: lines = open(path, encoding="utf-8").read().split("\n")
    except (OSError, UnicodeError) as e: return [], [f"file cannot be read: {e}"]
    for n, ln in enumerate(lines, 1):                                   # same split as queue_runner.parse
        if not ln.strip() or ln.lstrip().startswith("#"): continue
        p = [x.strip() for x in ln.split("|", 3)]
        if len(p) != 4: bad.append(f"line {n}: {len(p)} fields, needs 'id | slot | deps | command'"); continue
        try: int(p[1])
        except ValueError: bad.append(f"line {n} ({p[0]}): slot '{p[1]}' is not a number (use 0 or 1)"); continue
        jobs.append((n, p[0], [] if p[2] == "-" else [d.strip() for d in p[2].split(",")]))
    ids = [i for _, i, _ in jobs]
    bad += [f"job id {i} appears twice" for i in sorted({i for i in ids if ids.count(i) > 1})]
    return jobs, bad


def syntax(path):
    """paper 2026-12-30: every command through the runner's own wrapper with bash -n (a trailing # comments out its bracket)."""
    out = []
    for ln in open(path, encoding="utf-8").read().split("\n"):
        p = [x.strip() for x in ln.split("|", 3)]
        if not ln.strip() or ln.lstrip().startswith("#") or len(p) != 4: continue
        cmd = f"( {p[3].replace('{cpu}', '0')} ); __rc=$?; echo $__rc > 'x.rc'; exit $__rc"
        r = subprocess.run([BASH, "-n", "-c", cmd], capture_output=True, text=True)
        if r.returncode: out.append(f"{p[0]}: shell syntax error in the runner's wrapper: {r.stderr.strip()[-160:]}")
    return out


def guard_tags(command):
    """Part II (tag v112p*) stage tags the run guard watches for a job command: v112_run.py g <code>[@size], or stage_variant.py --name v112p..."""
    out = []
    for code, size in re.findall(r"v112_run\.py\s+g\s+(p\w*)(?:@(\d+))?", command): out.append(f"v112{code}_{size}geb" if size else f"v112{code}geb")
    if "stage_variant.py" in command and (m := re.search(r"--name[ =]+(v112p\w+)", command)):
        frm = re.search(r"--from[ =]+(\w+)", command); frm = frm.group(1) if frm else ""
        if frm == "b1": out += [m.group(1) + "b1"] + ([m.group(1) + "b"] if "--through" in command else [])
        elif frm == "b2": out.append(m.group(1) + "b")
    return out


def unlisted(path, folder):
    """paper 2027-01-02: a Part II job whose tag is not in the guard's what-if list (mitigation/MITIGATION_RUNS.txt next to the queue
    folder, as run_guard reads it) is refused here, before it is queued; otherwise the guard would stop it during the run."""
    mitf = os.path.join(folder, "..", "mitigation", "MITIGATION_RUNS.txt")
    try: listed = {l.split()[0] for l in open(mitf, encoding="utf-8") if l.strip() and not l.startswith("#")}
    except OSError: return [f"the run guard's what-if list cannot be read: {mitf}"]
    out = []
    for ln in open(path, encoding="utf-8").read().split("\n"):
        p = [x.strip() for x in ln.split("|", 3)]
        if not ln.strip() or ln.lstrip().startswith("#") or len(p) != 4: continue
        out += [f"{p[0]}: REFUSED, Part II tag {t} is not in the run guard's what-if list, so the guard would stop the run. Add a line '{t}  # reason' to {os.path.normpath(mitf)} first." for t in guard_tags(p[3]) if t not in listed]
    return out


def problems(folder=QUEUE, extra=None):
    """[(file name, problem)] for every job file in folder; extra = (stem, path) is checked as if it were already there."""
    files = {os.path.splitext(os.path.basename(f))[0]: f for f in glob.glob(os.path.join(folder, "*.txt"))}
    if extra: files[extra[0]] = extra[1]
    J, out = {}, []
    for stem, f in sorted(files.items()):
        jobs, bad = read(f); out += [(stem + ".txt", b) for b in bad]
        if not bad: J[stem] = jobs
    keys = {f"{s}:{i}" for s, js in J.items() for _, i, _ in js}
    for stem, js in J.items():
        try: log = open(os.path.join(folder, "..", stem + ".log"), encoding="utf-8", errors="replace").read()
        except OSError: log = ""
        for n, i, deps in js:
            if re.search(r" (start|end|skip) +%s\b" % re.escape(i), log): continue          # already run: its dependencies no longer matter
            for d in deps:
                kind, _, name = d.partition(":")
                if kind not in ("ok", "job"): continue
                if (name if ":" in name else f"{stem}:{name}") not in keys: out.append((stem + ".txt", f"line {n} ({i}): waits for {d}, which no readable job file has"))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--dir", default=QUEUE); ap.add_argument("--add"); ap.add_argument("--name"); a = ap.parse_args()
    if a.add and not a.name: sys.exit("--add needs --name <stem>")
    P = problems(a.dir, (a.name, a.add) if a.add else None)
    if a.add: P = [p for p in P if p[0] == a.name + ".txt"] + [(a.name + ".txt", m) for m in syntax(a.add) + unlisted(a.add, a.dir)]
    for f, m in P: print(f"QUEUE ALERT {f}: {m}")
    if a.add and not P: shutil.copyfile(a.add, os.path.join(a.dir, a.name + ".txt")); print(f"queued {a.name}.txt")
    if not a.add and not P: print("queue check: all job files readable")
    sys.exit(1 if P else 0)
