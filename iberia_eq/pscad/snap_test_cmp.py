"""Compares runs from a patched / unpatched snapshot with the true run (RUNLOG sec 58, agent claude-paper). usage: snap_test_cmp.py <truth> <patched> <unpatched> [--to 80] [--png out.png]
Pass rule set before the runs finished: patched within 5 mHz (machine speed) and 2 kV (60 ms mean voltage) of the truth up to r 80, and clearly closer than unpatched."""
import sys, re, glob, argparse, numpy as np
from concurrent.futures import ThreadPoolExecutor
ap = argparse.ArgumentParser(); ap.add_argument("runs", nargs=3); ap.add_argument("--to", type=float, default=80); ap.add_argument("--png"); ap.add_argument("--root", default="C:/PSCAD_work/claude-main/v2_runs"); a = ap.parse_args()
def load(r):
    d = f"{a.root}/{r}/"; t = open(d + "v2.infx", encoding="latin1").read(); ch = {}
    for m in re.finditer(r'name="([^"]+)" index="(\d+)"[^>]*dim="(\d+)"', t):
        for j in range(int(m[3])): ch[m[1] + (f"[{j}]" if int(m[3]) > 1 else "")] = int(m[2]) + j - 1
    for u in ("SyncUnit", "PumpUnit", "RES_Plant"):                                   # rebuilt cases number their units differently: rename by channel order = order of the units in Main.f
        o = []; [o.append(x) for x in (re.search(rf"{u}\((\d+)\)", c)[1] for c in sorted((c for c in ch if f"{u}(" in c), key=ch.get)) if x not in o]; mp = {x: str(i) for i, x in enumerate(o)}
        ch = {re.sub(rf"{u}\((\d+)\)", lambda m: f"{u}[{mp[m[1]]}]", c): i for c, i in ch.items()}
    fs = sorted(glob.glob(d + "v2_*.out"), key=lambda p: int(re.findall(r"_(\d+)\.out", p)[0]))
    def rd(f): L = [l.split() for l in open(f) if l.strip()][1:]; w = len(L[0]); return np.array([l for l in L if len(l) == w], float)
    with ThreadPoolExecutor(8) as ex: A = list(ex.map(rd, fs))
    n = min(len(x) for x in A); return A[0][:n, 0] - 12, np.hstack([x[:n, 1:] for x in A]), ch
D = [load(r) for r in a.runs]; C = [c for c in D[0][2] if all(c in d[2] and d[2][c] < d[1].shape[1] for d in D)]
t0 = max(d[0][0] for d in D); t1 = min(d[0][-1] for d in D); print(f"{len(C)} common channels, r {t0:.2f} to {t1:.2f}")
g = np.arange(t0 + .01, t1, .005); 
def I(d, c):
    if c.endswith("[0]"): y = np.sqrt(sum(d[1][:, d[2][c[:-3] + f"[{j}]"]] ** 2 for j in range(3))); y = np.convolve(np.pad(y, 30, mode='edge'), np.ones(61) / 61, 'valid')          # phase values -> line voltage rms, 60 ms mean (converter ripple)
    else: y = d[1][:, d[2][c]]
    return np.interp(g, d[0], y)
k = [c for c in C if re.search(r"SyncUnit\[\d+\]:Wspd", c)]; V = [c for c in C if re.search(r"(^|:)V_\w+\[0\]$", c)]
su = [I(D[0], c)[0] for c in k]; vu = [I(D[0], c)[0] for c in V]; print("start values of the true run: speed", np.round(su[:4], 4), "voltage", np.round(vu[:6], 3)); fs_ = 50 if np.median(su) > 40 and np.median(su) < 60 else 1; ks = 1e3 * (1 if fs_ == 50 else 50 if .9 < np.median(su) < 1.1 else 50 / 314.159265 if np.median(su) > 300 else np.nan); kv = 1 if np.median(vu) > 300 else 400 / (1 if np.median(vu) > .8 else np.nan)
S = {c: [I(d, c) for d in D] for c in k + V}
for lab, L, u in (("machine speed", k, "mHz"), ("bus voltage", V, "kV")):
    for hi in (76.5, 77.5, 79, a.to, t1):
        w = g <= hi; q = []
        for j in (1, 2): e = {c: np.abs(S[c][j] - S[c][0])[w].max() * (ks if u == 'mHz' else kv) for c in L}; m = max(e, key=e.get); q.append(f"{np.median(list(e.values())):8.3f} max {e[m]:8.3f} ({m.split('(0)')[-1]})")
        print(f"{lab:14s} to r {hi:5.1f} [{u}]  patched: median {q[0]} | unpatched: median {q[1]}")
if a.png:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    f = lambda d: np.mean([I(d, c) for c in k], 0) * ks / 1e3; car = next(c for c in V if "V_CAR" in c); fr = next((c for c in C if re.search(r"P_?FR", c)), None)
    P = [("Mean machine frequency [Hz]", f), ("Carmona voltage [kV]", lambda d: I(d, car) * kv)] + ([(f"{fr.split(':')[-1]} [as recorded]", lambda d: I(d, fr))] if fr else [])
    F, X = plt.subplots(len(P), 1, figsize=(8, 2.7 * len(P)), sharex=True)
    for x, (n, h) in zip(X, P):
        for d, l, s in zip(D, ("True run (v79h, own snapshot)", "Patched snapshot", "Unpatched snapshot"), (dict(color="k", lw=2.4), dict(color="#1f77b4", lw=1.4, ls="--"), dict(color="#d95f02", lw=1.2))): x.plot(g, h(d), label=l, **s)
        x.set_ylabel(n); x.grid(alpha=.3)
    X[0].legend(); X[-1].set_xlabel("Time r [s]"); F.tight_layout(); F.savefig(a.png, dpi=140); print("written", a.png)
