r"""Back up the GFM bench records to OneDrive (Paper_data/gfm/<case>/gfmb.gf81_x86/gfmb.npz, float32, every channel; the format of the paper
session's backup) and, with --delete, remove the raw .out files of a case once its copy is written and read back equal (S36 sec 67, disk).
Reference cases for bit-identity checks keep their raw files (--keep). usage: python gfm_backup.py [--delete] [--keep A1_gfl0n,A1_gfmoff,...]
"""
import argparse, glob, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); from legacy_out import load
ROOT = r"C:\PSCAD_work\claude-main\gfm"; DEST = r"C:\Users\Ibrahim\OneDrive - Østfold University College\PhD Projects\PSCAD\Paper_data\gfm"
ap = argparse.ArgumentParser(); ap.add_argument("--delete", action="store_true"); ap.add_argument("--keep", default="A1_gfl0n,A1_gfmoff,A1_gfl1t,A1_gfmp1t"); A = ap.parse_args()
keep = set(A.keep.split(",")); freed = 0; n = 0
for d in sorted(os.listdir(ROOT)):
    b = os.path.join(ROOT, d, "gfmb.gf81_x86"); outs = glob.glob(os.path.join(b, "gfmb_*.out"))
    if not outs or d in keep or d.startswith("F9_"): continue
    dst = os.path.join(DEST, d, "gfmb.gf81_x86", "gfmb.npz")
    try:
        if not os.path.exists(dst):
            t, c = load(b, "gfmb"); names = list(c); os.makedirs(os.path.dirname(dst), exist_ok=True)
            np.savez_compressed(dst, t=np.asarray(t), names=np.array(names), data=np.array([c[k] for k in names], dtype=np.float32))
        z = np.load(dst); t, c = load(b, "gfmb"); Y = z["data"]; nm = list(z["names"])
        if set(nm) != set(c) or len(z["t"]) != len(t): print(f"{d}: copy does not match, raw kept"); continue
        rel = max(float(np.max(np.abs(np.asarray(c[k]) - Y[i]))) / (float(np.max(np.abs(c[k]))) + 1e-12) for i, k in enumerate(nm))
        if rel > 1e-6: print(f"{d}: copy differs (rel {rel:.1e}), raw kept"); continue
    except Exception as e: print(f"{d}: {e!r}, raw kept"); continue
    n += 1
    if A.delete:
        for f in outs: freed += os.path.getsize(f); os.remove(f)
print(f"{n} cases backed up and checked; {'freed %.1f GB' % (freed / 1e9) if A.delete else 'raw kept (no --delete)'}")
