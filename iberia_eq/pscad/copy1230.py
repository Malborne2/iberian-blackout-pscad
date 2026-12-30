"""Groups 3a / 4a of the 2026-12-30 clean-up: copy with backup_records.py (one run at a time, >= 4 GB free memory,
>= 20 GB free disk), compare, then remove (3a: all but .snp and run.log; 4a: v2_*.out only)."""
import os, re, shutil, subprocess, sys, time, ctypes
os.environ.setdefault("PSCAD_WORK", "C:/PSCAD_work/claude-main")
sys.path.insert(0, "C:/PSCAD_work/claude-main/recover")
import clean1230 as c
sys.path.insert(0, c.S)
def free_gb():
    class M(ctypes.Structure): _fields_ = [("n", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(x, ctypes.c_ulonglong) for x in "a b c d e f g".split()]
    m = M(); m.n = ctypes.sizeof(M); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)); return m.b / 2**30
freed = {"3a": 0, "4a": 0}; kept = []
for g in ("3a", "4a"):
    for n in c.G[g]:
        d = f"{c.R}/{n}"
        if not os.path.isdir(d): kept.append(f"{n}: folder not there"); continue
        if c.used(n): kept.append(f"{n}: needed by {c.used(n)}"); continue
        while free_gb() < 4: time.sleep(120)
        if shutil.disk_usage(d).free / 2**30 < 20: kept.append(f"{n} and later: disk under 20 GB"); break
        p = subprocess.run([sys.executable, "-B", "C:/PSCAD_work/claude-paper/repo/iberia_eq/pscad/backup_records.py", "--dest", os.path.dirname(c.D), "--no-part2", "--jobs", "1", "--floor-gb", "20", "--runs", n], capture_output=True, text=True)
        why = f"backup exit {p.returncode}: {(p.stdout + p.stderr)[-200:]}" if p.returncode else c.npz_ok(n)
        if why: kept.append(f"{n}: {why}"); print("KEEP", n, why, flush=True); continue
        F = c.files(n); snp = [f for f in F if f.endswith(".snp")]
        rm = [f for f in F if re.search(r"v2_\d+\.out$", f)] if g == "4a" else [f for f in F if not (snp and (f.endswith(".snp") or os.path.basename(f) == "run.log"))]
        freed[g] += c.size(rm)
        for f in rm: os.remove(f)
        if not os.listdir(d): os.rmdir(d)
        print(g, n, "copied, compared, removed", flush=True)
print("freed GB", {k: round(v / 1e9, 2) for k, v in freed.items()}); print("kept:", kept or "none"); print("free disk GB", round(shutil.disk_usage(c.R).free / 2**30, 1))
