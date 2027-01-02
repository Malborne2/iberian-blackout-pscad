r"""Delete and keep lists for the old test runs before v102 (paper session 2027-01-02; claude-main). READS ONLY: it deletes nothing.
Scope: case folders directly in claude-main and record folders directly in claude-main\v2_runs whose names are v2..v101*, c130*, qlag* or don_*.
Keep: a folder that the live tools, a pending queue job, a v102-or-later case or record, a v102+ chain or (when unsure) a script of the paper
branch or snap_gate names. usage: python iberia_eq\pscad\cleanup_list.py   -> logs_s36\cleanup_{delete,keep}.tsv"""
import ctypes, glob, json, os, re, subprocess
W = r"C:\PSCAD_work\claude-main"; R = W + r"\v2_runs"; HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "..", "..", "logs_s36")
SCOPE = re.compile(r"^(v([2-9](?!\d)|[1-9]\d(?!\d)|10[01](?!\d))|c130|qlag|don_)", re.I)
LATER = re.compile(r"^v(10[2-9]|11\d)(?!\d)", re.I)
def rd(p):
    try: return open(p, encoding="utf-8", errors="replace").read()
    except OSError: return ""
def dirs(root): return [e.name for e in os.scandir(root) if e.is_dir(follow_symlinks=False)]
cases = [d for d in dirs(W) if SCOPE.match(d) and d.lower() != "v2_runs"]; records = [d for d in dirs(R) if SCOPE.match(d)]
names = {n.lower(): n for n in cases + records}
why = {}                                                              # lower-case name -> reasons
def keep(n, reason):
    if n.lower() in names: why.setdefault(n.lower(), set()).add(reason)
TOK = re.compile(r"[A-Za-z0-9_]+")
PATH = re.compile(r"(?:claude-main|v2_runs)(?:\\\\|\\|/)+(?:v2_runs(?:\\\\|\\|/)+)?([A-Za-z0-9_\-]+)", re.I)

# 1 known inputs of stage C and of a new stage A (dependency check, RUNLOG sec 477)
for n, r in (("v97kg", "stage C reads its Main.f and v2.map (shift_levels)"), ("v97kgb", "stage C takes its level shifts from this record"),
             ("v6j12csk2V52", "source case of v112 (new stage A)"), ("v6i_b20s", "settle record for a new stage A")): keep(n, r)
# 2 v102-or-later cases and records: paths in their files, and the replay 'from ... settle ...' line
later_cases = [d for d in dirs(W) if LATER.match(d)]; later_records = [d for d in dirs(R) if LATER.match(d)]
for root, ds, pats in ((W, later_cases, ("*.json", "*.txt", "*.pscx", "*.log", "*.bat", "v2.gf81_x86/*.f", "v2.gf81_x86/*.bat")), (R, later_records, ("*.json", "*.txt", "*.log"))):
    for d in ds:
        for pat in pats:
            for f in glob.glob(os.path.join(root, d, pat)):
                t = rd(f)
                for n in set(PATH.findall(t)): keep(n, f"path in {d}\\{os.path.basename(f)}")
                for m in re.findall(r"^variant \S+ from \S*?([A-Za-z0-9_]+), settle (\S+)", t, re.M):
                    for n in m: keep(n, f"source or settle of {d}")
# 3 build logs of v102+ stages
for f in glob.glob(os.path.join(HERE, "build_v1[01]*.out")):
    if LATER.match(os.path.basename(f)[6:]):
        for n in set(PATH.findall(rd(f))): keep(n, f"path in {os.path.basename(f)}")
# 4 live tools (and what they import), v102+ chains, pending jobs
seeds = ["run_guard", "affinity_guard", "queue_runner", "queue_check", "run_dashboard", "stage_variant", "build_rt", "run_v2", "v112_run", "r_run", "r2_run",
         "y_run", "bk_run", "bkc_run", "pvg_run", "compress_records", "ref_check", "measure_gate", "case_diff", "report_overlay", "r_flags", "make_replay", "shift_levels"]
seen = set(); todo = list(seeds)
while todo:
    n = todo.pop(); p = os.path.join(HERE, n + ".py")
    if n in seen or not os.path.exists(p): continue
    seen.add(n); t = rd(p)
    todo += re.findall(r"^\s*(?:import|from)\s+([A-Za-z_]\w*)", t, re.M) + re.findall(r"[\"']([A-Za-z_]\w*)\.py[\"']", t)
    if n == "run_dashboard": continue                                  # names there are display labels only
    code = "\n".join(l.split("#")[0] for l in t.splitlines())
    for m in set(TOK.findall(code)): keep(m, f"named in {n}.py" + (" (its declared snapshot test)" if n == "snap_gate" else ""))
for k, v in json.load(open(os.path.join(HERE, "best_chain.json"))).items():
    if LATER.match(k):
        for m in set(TOK.findall(json.dumps({a: c for a, c in v.items() if a != "note"}))): keep(m, f"chain {k}")
Q = r"C:\PSCAD_work\claude-main\repo\iberia_eq\pscad"
for f in glob.glob(Q + r"\queue.d\*.txt"):
    log = rd(Q + "\\" + os.path.basename(f)[:-4] + ".log")
    for line in rd(f).splitlines():
        j = line.split("|")[0].strip()
        if "|" in line and not line.startswith("#") and not re.search(r" (end|skip|drop) +%s\b" % re.escape(j), log):
            for m in set(TOK.findall(line)): keep(m, f"pending job {j}")
# 5 when unsure: records and cases named by a plotting, scoring or paper script of the paper branch
B = "origin/agent/claude-paper/part2-campaign"
top = os.path.join(HERE, "..", "..")
def git(*a): return subprocess.run(["git", "-C", top] + list(a), capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
for f in git("ls-tree", "-r", "--name-only", B).splitlines():
    if f.endswith(".py") and re.search(r"paper|fig|plot|table|score|overlay", f, re.I):
        code = "\n".join(l.split("#")[0] for l in git("show", f"{B}:{f}").splitlines())
        for m in set(TOK.findall(code)): keep(m, f"named in paper branch {os.path.basename(f)}")

# sizes, reparse points, and the two lists
k32 = ctypes.windll.kernel32; k32.GetCompressedFileSizeW.restype = ctypes.c_ulong
def size(root):
    tot = disk = 0; links = []; stack = [root]
    while stack:
        for e in os.scandir(stack.pop()):
            st = e.stat(follow_symlinks=False)
            if st.st_file_attributes & 0x400: links.append(e.path); continue            # junction or link: never followed
            if e.is_dir(follow_symlinks=False): stack.append(e.path); continue
            hi = ctypes.c_ulong(0); lo = k32.GetCompressedFileSizeW(e.path, ctypes.byref(hi))
            tot += st.st_size; disk += (hi.value << 32) + lo if lo != 0xFFFFFFFF else st.st_size
    return tot, disk, links
os.makedirs(OUT, exist_ok=True); dele, kept = [], []
for root, lst, kind in ((W, cases, "case"), (R, records, "record")):
    for d in sorted(lst, key=str.lower):
        p = os.path.join(root, d)
        if os.path.dirname(os.path.realpath(p)).lower() != root.lower() or os.lstat(p).st_file_attributes & 0x400:
            kept.append((kind, p, 0, 0, "is a link or resolves outside the two places")); continue
        t, k, links = size(p); r = sorted(why.get(d.lower(), ()))
        if links: r.append(f"contains {len(links)} link(s)")
        (kept if r else dele).append((kind, p, t, k, "; ".join(r[:3]) + (f" (+{len(r) - 3} more)" if len(r) > 3 else "")))
for fn, rows in (("cleanup_delete.tsv", dele), ("cleanup_keep.tsv", kept)):
    with open(os.path.join(OUT, fn), "w", encoding="utf-8", newline="\n") as f:
        f.write("kind\tpath\tbytes\tbytes_on_disk\treason\n")
        for x in rows: f.write("\t".join(map(str, x)) + "\n")
    for kind in ("case", "record"):
        s = [x for x in rows if x[0] == kind]
        print(f"{fn} {kind}: {len(s)} folders, {sum(x[2] for x in s) / 1e9:.1f} GB ({sum(x[3] for x in s) / 1e9:.1f} GB on disk)")
print("out:", os.path.abspath(OUT))
