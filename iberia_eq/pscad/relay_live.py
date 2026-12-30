r"""Badajoz 4a (646.67) relay on the voltage of an emergent G run against its clock run (RUNLOG sec 183, claude-paper).
usage: python relay_live.py <folder with the emergent record> <emergent build> <clock run> [<Vt1>:<Tt1> ...]
Prints both filtered voltages, the shift between them, the longest pickup of the given settings, and the Vt1 bands for r 76.44 when the clock
record's end is moved by the shift of the last 4 s that both records share."""
import os, sys, numpy as np; from scipy.signal import lfilter
sys.path.append("C:/PSCAD_work/claude-main/w36/iberia_eq/pscad"); import night_common as n; import legacy_out
def get(folder, build):
    W = n.W; old = legacy_out.load; legacy_out.load = lambda f, c: old(folder, c)
    try: return n.vdf("x", build)
    finally: legacy_out.load = old
flt = lambda r, v, T: lfilter([(a := (r[1] - r[0]) / (T + r[1] - r[0]))], [1, a - 1], v, zi=[v[0] * (1 - a)])[0]
def first(r, up, tt):
    e = np.flatnonzero(np.diff(np.r_[0, up.astype(int), 0])); a, b = e[::2], e[1::2] - 1; ok = (r[b] - r[a] >= tt) | (b == len(r) - 1)
    return (r[a[ok]][0] + tt if ok.any() else np.nan), (max(r[b] - r[a]) if len(a) else 0)
folder, build, clock = sys.argv[1:4]; r, v, T = get(folder, build); rc, vc, _ = get(f"{n.W}/v2_runs/{clock}", clock[:-1])
f, fc = flt(r, v, T), flt(rc, vc, T); end = r[-1]; print(f"{build} to r {end:.2f}, Trel {T}")
for t in (58, 60, 62, 64, 66, 68, 70, 71, 72, 73, 74, 75, 76): m = lambda x, y: y[(x > t - .5) & (x <= t + .5)]; print(t, " ".join(f"{q.mean():.4f} ({q.min():.4f}-{q.max():.4f})" if len(q) else "-" for q in (m(r, f), m(rc, fc))))
s = np.interp(np.arange(end - 4, end, .02), r, f).mean() - np.interp(np.arange(end - 4, end, .02), rc, fc).mean(); print(f"shift emergent - clock, last 4 s: {s:+.4f}")
k = rc > end; R = np.r_[r, rc[k]]; F = np.r_[f, fc[k] + s]; q = (R > 57.8) & (R < 76.4); R, F = R[q], F[q]
for a in sys.argv[4:]:
    x, tt = map(float, a.split(":")); print(a, "trip r %.2f, longest pickup %.2f s" % first(R, F > x, tt))
for tt in (3, 4, 5, 6, 6.77, 7.5, 9, 11, 13):
    th = np.arange(F.min(), F.max(), .0001); X = np.array([first(R, F > x, tt)[0] for x in th]); ok = np.abs(X - 76.44) <= .24
    print(f"Tt1 {tt}: " + (f"{th[ok].min():.4f}-{th[ok].max():.4f}" if ok.any() else "none"))
