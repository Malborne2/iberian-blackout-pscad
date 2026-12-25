r"""Copy the records behind the paper figures to a synced folder (owner, 2026-12-25: plot data of the paper is kept in OneDrive).

usage: python iberia_eq/pscad/backup_records.py --dest <folder> [--root C:/PSCAD_work/claude-main] [--runs <run> ...] [--bench <pattern> ...] [--no-part2] [--jobs 3]
- Part II runs (v2_runs/v68lim*c/v2.npz, finished only) are copied byte for byte and compared by SHA-256; model file, settings and run log go along.
- --runs (best run and its earlier stages, control chain) and --bench (gfm/<pattern>) are raw .out folders: written as npz (all channels, float32), read back and compared.
- Records in which Granada is back in service at r 76 are refused (INVALID).
- Only new or changed records are written; nothing is deleted, neither at the source nor at the destination.
Layout: <dest>/v2_runs/<run>/v2.npz, <dest>/gfm/<case>/gfmb.gf81_x86/gfmb.npz, <dest>/results. legacy_out.load() reads it, so figure scripts run with --root <dest>.
"""
import argparse, fnmatch, glob, hashlib, os, shutil, sys, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from legacy_out import load
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""): h.update(b)
    return h.hexdigest()
def small(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if not os.path.exists(dst) or os.path.getsize(dst) != os.path.getsize(src) or os.path.getmtime(dst) < os.path.getmtime(src) - 2: shutil.copy2(src, dst)
def granada_out(npz):
    """A Part II record starts at r 76 with Granada tripped; False if the plant is back in service there (base D fault of 2026-12-25)."""
    with np.load(npz, allow_pickle=True) as z:
        n = [str(x) for x in z["names"]]; return "T_R1_Granada" not in n or z["data"][n.index("T_R1_Granada")][:50].min() > 0.5
def one(job):
    kind, src, dst, extra = job
    try:
        if kind == "copy" and not (os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(src) - 2) and not granada_out(src): return "INVALID (Granada back in service at r 76)", src, 0
        for s, d in extra:
            if os.path.exists(s): small(s, d)
        if kind == "copy":
            if os.path.exists(dst) and os.path.getsize(dst) == os.path.getsize(src) and os.path.getmtime(dst) >= os.path.getmtime(src) - 2: return "kept", dst, 0
            os.makedirs(os.path.dirname(dst), exist_ok=True); tmp = dst + ".part"; shutil.copy2(src, tmp)
            if sha(tmp) != sha(src): os.remove(tmp); return "FAILED compare", src, 0
        else:
            folder, case = src; new = max(os.path.getmtime(x) for x in glob.glob(os.path.join(folder, case + "*.*")))
            if os.path.exists(dst) and os.path.getmtime(dst) >= new: return "kept", dst, 0
            t, c = load(folder, case); n = list(c); D = np.array([c[k] for k in n], dtype=np.float32); os.makedirs(os.path.dirname(dst), exist_ok=True); tmp = dst + ".part"
            with open(tmp, "wb") as f: np.savez_compressed(f, t=np.asarray(t), names=np.array(n), data=D)
            with np.load(tmp) as z:
                if not (np.array_equal(z["data"], D, equal_nan=True) and np.array_equal(z["t"], np.asarray(t))): raise ValueError("read-back differs")
        os.replace(tmp, dst); return "written", dst, os.path.getsize(dst)
    except Exception as e: return "FAILED " + repr(e)[:150], str(src), 0
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--dest", required=True); ap.add_argument("--root", default="C:/PSCAD_work/claude-main"); ap.add_argument("--runs", nargs="*", default=[])
    ap.add_argument("--bench", nargs="*", default=[]); ap.add_argument("--no-part2", action="store_true"); ap.add_argument("--jobs", type=int, default=3); ap.add_argument("--floor-gb", type=float, default=18); A = ap.parse_args()
    J, now, R, W = [], time.time(), A.root, A.dest
    if not A.no_part2:
        for f in sorted(glob.glob(f"{R}/v2_runs/v68lim*c/v2.npz")):
            if now - os.path.getmtime(f) < 120: continue
            run = os.path.basename(os.path.dirname(f)); d = f"{W}/v2_runs/{run}"
            J.append(("copy", f, f"{d}/v2.npz", [(f"{R}/v2_runs/{run}/run.log", f"{d}/run.log")] + [(f"{R}/{run[:-1]}/{x}", f"{d}/model/{x}") for x in ("v2.pscx", "replay_settings.txt")]))
        for x in ("results.csv", "part2_runs.json", "events.log", "STATUS.md"): small(f"{R}/w36/iberia_eq/pscad/mitigation/part2/{x}", f"{W}/results/{x}")
        small(f"{R}/w36/iberia_eq/pscad/mitigation/gfm/gate_a.csv", f"{W}/results/gate_a.csv")
    for run in A.runs: J.append(("npz", (f"{R}/v2_runs/{run}", "v2"), f"{W}/v2_runs/{run}/v2.npz", [(f"{R}/v2_runs/{run}/run.log", f"{W}/v2_runs/{run}/run.log")]))
    for d in sorted(glob.glob(f"{R}/gfm/*/gfmb.gf81_x86/gfmb.infx")):
        case = d.replace("\\", "/").split("/")[-3]
        if any(fnmatch.fnmatch(case, p) for p in A.bench): J.append(("npz", (os.path.dirname(d), "gfmb"), f"{W}/gfm/{case}/gfmb.gf81_x86/gfmb.npz", []))
    if shutil.disk_usage(R).free / 1e9 < A.floor_gb: sys.exit("not enough free disk: nothing copied")
    S = {}; tot = 0
    with ProcessPoolExecutor(A.jobs) as e:
        for s, p, n in e.map(one, J): S[s.split()[0]] = S.get(s.split()[0], 0) + 1; tot += n; (s.startswith(("FAILED", "INVALID")) and print(s, p))
    print(f"{len(J)} records: {S}, new {tot / 1e6:.0f} MB; folder now {sum(os.path.getsize(os.path.join(a, f)) for a, _, b in os.walk(W) for f in b) / 1e6:.0f} MB"); sys.exit(any(k.startswith("FAILED") for k in S))
