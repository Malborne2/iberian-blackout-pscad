r"""Keep the finished run records compressed (S36 sec 137; paper session 2026-12-27). NTFS compression (compact /c): lossless, files read as before,
nothing is deleted. S36 sec 160: LZX (compact /exe:lzx, 3.6 to 1 on .out text, tested byte for byte on v71kb1) instead of NTFS
compression; a folder done gets the marker lzx.done. Every --every s: each folder of v2_runs whose run.log says "run done" and was last written more than --age s ago has its
uncompressed .out files compressed, one folder at a time, at idle priority on the compact cores. Folders of live or stopped runs are left alone.
usage: python iberia_eq\pscad\compress_records.py [--once] [--dry]
"""
import argparse, ctypes, glob, os, subprocess, time
ap = argparse.ArgumentParser(); ap.add_argument("--once", action="store_true"); ap.add_argument("--dry", action="store_true")
ap.add_argument("--every", type=int, default=600); ap.add_argument("--age", type=int, default=900)
ap.add_argument("--cpus", default="17,18,19,20,21,22,23"); a = ap.parse_args()
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs")
k = ctypes.windll.kernel32; k.GetCurrentProcess.restype = ctypes.c_void_p
k.SetProcessAffinityMask.argtypes = [ctypes.c_void_p, ctypes.c_size_t]; k.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_uint]
k.SetProcessAffinityMask(k.GetCurrentProcess(), sum(1 << int(c) for c in a.cpus.split(","))); k.SetPriorityClass(k.GetCurrentProcess(), 0x40)   # idle; children inherit
k.CreateFileW.restype = ctypes.c_void_p; k.CloseHandle.argtypes = [ctypes.c_void_p]
def in_use(L):                                                # opened with no sharing: fails if any process holds the file
    for f in L:
        h = k.CreateFileW(f, 0x80000000, 0, None, 3, 0, None)
        if h in (None, ctypes.c_void_p(-1).value): return True
        k.CloseHandle(h)
    return False
def todo(d):
    log = os.path.join(d, "run.log")
    if not os.path.exists(log) or time.time() - os.path.getmtime(log) < a.age: return []
    t = open(log, encoding="utf-8", errors="replace").read()     # a run stopped after the collapse has no "run done:" line
    if "run done:" not in t and "record kept, run counts as finished" not in t: return []
    L = glob.glob(os.path.join(d, "*.out")); mark = os.path.join(d, "lzx.done")
    if os.path.exists(mark) and all(os.path.getmtime(f) <= os.path.getmtime(mark) for f in L): return []
    return L
while True:
    for d in sorted(glob.glob(os.path.join(RUNS, "*"))):
        try:
            L = todo(d)
            if not L: continue
            if in_use(L): print(time.strftime("%m-%d %H:%M:%S"), os.path.basename(d), "in use, left for the next pass", flush=True); continue
            print(time.strftime("%m-%d %H:%M:%S"), os.path.basename(d), len(L), "files", f"{sum(map(os.path.getsize, L)) / 1e9:.2f} GB", flush=True)
            if not a.dry:
                for f in L:                                    # one file at a time: the plain copy needs little room
                    if os.stat(f).st_file_attributes & 0x800: subprocess.run(["compact", "/u", "/i", "/q", f], capture_output=True)
                    subprocess.run(["compact", "/c", "/exe:lzx", "/i", "/q", f], capture_output=True)
                open(os.path.join(d, "lzx.done"), "w").close()
        except OSError as e: print(d, e, flush=True)
    if a.once or a.dry: break
    time.sleep(a.every)
