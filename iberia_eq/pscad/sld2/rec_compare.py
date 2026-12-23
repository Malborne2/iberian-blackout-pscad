r"""Channel-by-channel comparison of two PSCAD records (claude-sld, S36): readable case vs original chain.
usage: python rec_compare.py <run folder A> <run folder B> [--t0 0 --t1 12.05] [--top 15]
Run folders are full paths or names under PSCAD_RUNS. Prints channels only in one record, then per channel the largest absolute
difference over [t0, t1] relative to the channel's range in A; the --top worst channels and a summary line."""
import argparse, os, sys, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); from legacy_out import load
ap = argparse.ArgumentParser(); ap.add_argument("a"); ap.add_argument("b"); ap.add_argument("--t0", type=float, default=-1e9)
ap.add_argument("--t1", type=float, default=1e9); ap.add_argument("--top", type=int, default=15); A = ap.parse_args()
def path(r): return r if os.path.isabs(r) else os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), r)
ta, ca = load(path(A.a), "v2"); tb, cb = load(path(A.b), "v2")
only_a, only_b = sorted(set(ca) - set(cb)), sorted(set(cb) - set(ca))
print(f"A {A.a}: {len(ca)} channels, t {ta[0]:.3f}-{ta[-1]:.3f} | B {A.b}: {len(cb)} channels, t {tb[0]:.3f}-{tb[-1]:.3f}")
if only_a or only_b: print("only in A:", only_a[:10], "| only in B:", only_b[:10])
m = (ta >= max(A.t0, tb[0])) & (ta <= min(A.t1, tb[-1])); t = ta[m]; rows = []
for k in sorted(set(ca) & set(cb)):
    ya = np.asarray(ca[k])[m]; yb = np.interp(t, tb, np.asarray(cb[k]))
    rng = max(np.ptp(ya), np.abs(ya).max() * 1e-3, 1e-9); d = np.abs(ya - yb); i = int(d.argmax())
    rows.append((d[i] / rng, k, d[i], t[i], rng))
rows.sort(reverse=True)
print(f"compared {len(rows)} channels over t {t[0]:.3f}-{t[-1]:.3f} s ({len(t)} samples)")
for r, k, d, tt, rng in rows[:A.top]: print(f"  {k:28s} max |A-B| {d:11.5g} at t {tt:8.3f}  ({100 * r:7.3f} % of range {rng:.4g})")
rel = np.array([r[0] for r in rows])
print(f"SUMMARY: channels with max diff < 0.1 % of range: {np.sum(rel < 1e-3)}/{len(rel)}; < 1 %: {np.sum(rel < 1e-2)}; worst {100 * rel.max():.3f} %")
