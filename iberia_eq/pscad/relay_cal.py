r"""Offline settings that make Granada (394.44) and Badajoz 4a (646.67) trip on their own relay, from a recorded clock run (RUNLOG sec 174, claude-paper).
Granada: only samples before its clock trip count (the trip itself raises the voltage). The record before r 55 comes from the K stage (<v>kb1).
Relay as RES_Plant.f: VMF = lag(VDF, Trel); on-delay Tt1 on VMF > Vt1, reset on any dip below. Pickup must hold to the report's trip time.
usage: python relay_cal.py <g run> [<g run> ...]     env RECAL_W36 = folder of night_common.py (read only)
Prints, per plant and delay, the Vt1 band [pu] whose trip lies within the tolerance; width of the band = robustness (0.0001 pu = 0.04 kV)."""
import os, re, sys, numpy as np; from concurrent.futures import ProcessPoolExecutor; from scipy.signal import lfilter
W36 = os.environ.get("RECAL_W36", "C:/PSCAD_work/claude-main/w36/iberia_eq/pscad")
def pick(r, up, tt):
    """time of the first on-delay expiry; if still running at the record end, pickup + tt"""
    e = np.flatnonzero(np.diff(np.r_[0, up.astype(int), 0])); a, b = e[::2], e[1::2] - 1
    if not len(a): return np.nan
    last = b == len(r) - 1; ok = (r[b] - r[a] >= tt) | last
    return r[a[ok]][0] + tt if ok.any() else np.nan
def one(run):
    sys.path.append(W36); import night_common as n; out = []; build = run[:-1]
    for name, sb, target, tol, tts in (("Granada", "394.44", 57.22, .25, (.02, .1, .3, .5, 1.0)), ("Badajoz", "646.67", 76.44, .25, (3., 5., 6., 6.77, 7.5, 9.))):
        r, v, trel = n.vdf(run, build, sb); k1 = re.sub(r"gp?b$", "b1", run); r1, v1, _ = n.vdf(k1, build.rstrip("p")[:-1], sb); q = r1 < r[0]; seam = v[:20].mean() - v1[q][-20:].mean(); r, v = np.r_[r1[q], r], np.r_[v1[q], v]; m = np.isfinite(v) & (r > 40); r, v = r[m], v[m]; h = float(np.median(np.diff(r))); g = np.arange(r[0], r[-1], h); v = np.interp(g, r, v)
        a = h / (trel + h); f = lfilter([a], [1, a - 1], v, zi=[v[0] * (1 - a)])[0]
        if name == "Granada": k = g < target - .005; g, f = g[k], f[k]
        lo = 1.0; res = []; th = np.arange(f[g > 55].min() - .005, f.max() + .001, .0001)
        for tt in tts:
            T = np.array([pick(g, f > x, tt) for x in th]); ok = np.abs(T - target) <= tol
            res.append(f"    Tt1 {tt:5.2f}: " + (f"Vt1 {th[ok].min():.4f}-{th[ok].max():.4f} ({ok.sum()} steps), trips r {np.nanmin(T[ok]):.2f}-{np.nanmax(T[ok]):.2f}" if ok.any() else f"none; closest r {T[np.nanargmin(np.abs(T - target))]:.2f} at {th[np.nanargmin(np.abs(T - target))]:.4f}" if np.isfinite(T).any() else "none"))
        out += [f"{run} {name} Trel {trel} seam {seam:+.4f}: VMF r 50 / 55 / 57 / end {f[np.searchsorted(g, 50)]:.4f} {f[np.searchsorted(g, 55)]:.4f} {f[np.searchsorted(g, 57)]:.4f} {f[-1]:.4f} (record to r {g[-1]:.2f}), max before r 56.9 {f[g < 56.9].max():.4f}"] + res
    return "\n".join(out)
if __name__ == "__main__":
    with ProcessPoolExecutor(3) as ex: [print(x, flush=True) for x in ex.map(one, sys.argv[1:])]
