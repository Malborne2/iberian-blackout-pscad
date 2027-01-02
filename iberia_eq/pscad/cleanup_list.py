r"""Delete and keep lists for the old test runs before v102 (paper session 2027-01-02; claude-main). READS ONLY: it deletes nothing.
Scope: case folders directly in claude-main and record folders directly in claude-main\v2_runs whose names are v2..v101*, c130*, qlag* or don_*.
Keep: the paper session's list (2027-01-02) plus the source cases of v97kg; checked by a dry build with the delete list hidden (cleanup_dry.py).
usage: python iberia_eq\pscad\cleanup_list.py   -> logs_s36\cleanup_{delete,keep}.tsv"""
import ctypes, json, os, re
W = r"C:\PSCAD_work\claude-main"; R = W + r"\v2_runs"; HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "..", "..", "logs_s36")
SCOPE = re.compile(r"^(v([2-9](?!\d)|[1-9]\d(?!\d)|10[01](?!\d))|c130|qlag|don_)", re.I)
def rd(p):
    try: return open(p, encoding="utf-8", errors="replace").read()
    except OSError: return ""
def dirs(root): return [e.name for e in os.scandir(root) if e.is_dir(follow_symlinks=False)]
cases = [d for d in dirs(W) if SCOPE.match(d) and d.lower() != "v2_runs"]; records = [d for d in dirs(R) if SCOPE.match(d)]
names = {n.lower(): n for n in cases + records}
why = {}                                                              # lower-case name -> reasons
def keep(n, reason):
    if n.lower() in names: why.setdefault(n.lower(), set()).add(reason)

# keep rules of the paper session (2027-01-02, second message); everything else in scope can go
for n, r in (("v97kg", "stage C reads its Main.f and v2.map (shift_levels)"), ("v97k", "v97kg is a variant of v97k"), ("v97", "stage A case that v97k and v97kg come from"),
             ("v6j12csk2V52", "source case of v112 and v102 (new stage A)"), ("v97a", "paper keep list: record"), ("v97kb1", "paper keep list: record (v97kg starts from it)"),
             ("v97kgb", "stage C takes its level shifts from this record"), ("v6i_b20s", "settle record for a new stage A"), ("v6i_b20r", "paper keep list: record")): keep(n, r)
for n in ("v76kgb", "v76b1", "v76kb1", "v79hb1", "v79hkb1"): keep(n, "snapshot read by snap_gate's declared test")
# verify references of ref_check.py (best_chain.json: stage_build, best run, twin reference): every stage build is diffed against them
J = json.load(open(os.path.join(HERE, "best_chain.json"), encoding="utf-8"))
for n in list(J["stage_build"].values()) + [J["best"], J["best_twin"]["run"], J["best"][:-1], J["best_twin"]["run"][:-1]]:
    for suf in ("", "a", "b1", "b", "c"): keep(n + suf, "verify reference or best run (best_chain.json)")

# sources from which v102, v105 and v112 cases are built (replay_settings 'from ..., settle ...')
for d in dirs(W):
    if re.match(r"v(102|105|112)(?!\d)", d):
        for m in re.findall(r"^variant \S+ from ([^,\s]+)(?:, settle (\S+))?", rd(os.path.join(W, d, "replay_settings.txt")), re.M):
            for n in m:
                if n: keep(re.split(r"[\\/]", n)[-1], f"source or settle of {d}")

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
