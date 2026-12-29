r"""Delete the waveform files (*.out, *.psout) of exactly the named runs (user clean-up 2026-12-29, confirmed by the paper session).
usage: python strip_outputs.py --list <names.json> --group A|C [--keep run,run] [--verify <Paper_data>] [--do]      (dry run without --do)
Snapshots, cases, run.log and channel lists stay. --verify <dest>: only a run whose copy <dest>\v2_runs\<run>\v2.npz has the same
channel count, end time and last sample of every channel as the raw files (legacy_out.load of both) is stripped."""
import argparse, json, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from legacy_out import load
ap = argparse.ArgumentParser(); ap.add_argument("--list", required=True); ap.add_argument("--group", required=True); ap.add_argument("--keep", default="")
ap.add_argument("--verify", default=""); ap.add_argument("--do", action="store_true"); A = ap.parse_args()
RUNS = r"C:\PSCAD_work\claude-main\v2_runs"
keep = set(filter(None, A.keep.split(",")))
names = [n for n in json.load(open(A.list, encoding="utf-8"))[A.group] if n not in keep]
def raw(d): return [os.path.join(a, f) for a, _, fs in os.walk(d) for f in fs if f.lower().endswith((".out", ".psout"))]
total = 0; done = 0; skipped = []
for n in names:
    d = os.path.join(RUNS, n); o = raw(d)
    if not o: continue
    if time.time() - max(map(os.path.getmtime, o)) < 6 * 3600: skipped.append(f"{n}: written in the last 6 h"); continue
    if A.verify:
        z = os.path.join(A.verify, "v2_runs", n)
        try:
            if not os.path.exists(os.path.join(z, "v2.npz")): raise RuntimeError("no copy")
            t, c = load(d, "v2"); t2, c2 = load(z, "v2")
            if set(c) != set(c2): raise RuntimeError(f"channels {len(c)} raw, {len(c2)} copy")
            if len(t) != len(t2) or abs(t[-1] - t2[-1]) > 1e-6: raise RuntimeError(f"end {t[-1]} raw, {t2[-1]} copy")
            bad = [k for k in c if not np.isclose(c[k][-1], c2[k][-1], rtol=1e-5, atol=1e-6, equal_nan=True)]
            if bad: raise RuntimeError(f"last sample differs: {bad[:3]}")
        except Exception as e:
            skipped.append(f"{n}: {str(e)[:120]}"); continue
    size = sum(map(os.path.getsize, o))
    if A.do:
        for f in o: os.remove(f)
    total += size; done += 1
print(f"{'deleted' if A.do else 'would delete'}: outputs of {done} runs, {total / 2**30:.2f} GiB (file sizes); kept by name: {sorted(keep)}")
for s in skipped: print("  kept", s)
